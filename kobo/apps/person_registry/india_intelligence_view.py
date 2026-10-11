import json
from collections import Counter
from pathlib import Path


INTELLIGENCE_FILE = Path("/srv/src/kpi/kobo/apps/person_registry/generated/india_people_intelligence.json")


def _safe_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _load_people():
    if not INTELLIGENCE_FILE.exists():
        return _load_people_from_database()
    try:
        payload = json.loads(INTELLIGENCE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return _load_people_from_database()
    people = payload.get("people") or []
    if not people:
        return _load_people_from_database()
    return people, payload


def _load_people_from_database():
    import random
    from django.db.models import Count
    from django.utils import timezone
    from kobo.apps.person_registry.models import Person

    try:
        from kobo.apps.person_registry.management.commands.seed_india_intelligence_demo import LOCATIONS
    except Exception:
        LOCATIONS = [
            ("Delhi", "New Delhi", "Dwarka", 28.5921, 77.0460),
            ("Maharashtra", "Mumbai", "Dharavi", 19.0380, 72.8538),
            ("Karnataka", "Bengaluru", "Yelahanka", 13.1007, 77.5963),
            ("Tamil Nadu", "Chennai", "Tambaram", 12.9249, 80.1000),
            ("West Bengal", "Kolkata", "Salt Lake", 22.5726, 88.4339),
        ]

    location_lookup = {
        f"{place}, {district}, {state}".lower(): (state, district, place, lat, lng)
        for state, district, place, lat, lng in LOCATIONS
    }

    people = []
    qs = (
        Person.objects
        .filter(person_code__startswith="P-INDIA-")
        .annotate(forms_completed_count=Count("linked_submissions"))
        .order_by("person_code")
    )
    for person in qs.iterator(chunk_size=2000):
        code = str(person.person_code or "")
        try:
            index = int(code.rsplit("-", 1)[1])
        except Exception:
            index = person.id or 1

        village = str(person.village or "")
        location = location_lookup.get(village.lower())
        if location:
            state, district, place, base_lat, base_lng = location
        else:
            state, district, place, base_lat, base_lng = LOCATIONS[(index - 1) % len(LOCATIONS)]

        rng = random.Random(20260709 + index)
        quality_seed = index % 29
        risk_seed = index % 37

        if risk_seed == 0:
            health_status, risk_level, health_score = "Critical", "critical", 28 + (index % 10)
        elif risk_seed in (5, 11, 17, 23, 31):
            health_status, risk_level, health_score = "At risk", "high", 43 + (index % 15)
        elif risk_seed in (3, 9, 15, 21, 27, 33):
            health_status, risk_level, health_score = "Needs follow-up", "medium", 62 + (index % 14)
        else:
            health_status, risk_level, health_score = "Healthy", "low", 79 + (index % 18)

        if quality_seed in (0, 13):
            data_quality, quality_score = "Bad", 35 + (index % 18)
        elif quality_seed in (4, 8, 16, 22):
            data_quality, quality_score = "Review", 61 + (index % 16)
        else:
            data_quality, quality_score = "Good", 82 + (index % 16)

        sentiment = "Positive" if health_score >= 70 and data_quality != "Bad" else "Negative"
        flags = []
        if not str(person.phone or ""):
            flags.append("missing phone")
        if not str(person.date_of_birth or ""):
            flags.append("missing DOB")
        if data_quality == "Bad":
            flags.append("poor data quality")
        if risk_level in ("high", "critical"):
            flags.append("health follow-up")
        if health_status == "Critical":
            flags.append("urgent case")

        conditions = ["No active concern"] if health_status == "Healthy" else ["Follow-up needed", "Data review"]
        if risk_level in ("high", "critical"):
            conditions.append("High risk case")

        people.append({
            "person_code": code,
            "full_name": person.full_name or "",
            "phone": person.phone or "",
            "age": person.age or "",
            "date_of_birth": person.date_of_birth or "",
            "village": village or f"{place}, {district}, {state}",
            "state": state,
            "district": district,
            "place": place,
            "lat": round(base_lat + rng.uniform(-0.18, 0.18), 6),
            "lng": round(base_lng + rng.uniform(-0.18, 0.18), 6),
            "health_status": health_status,
            "health_score": health_score,
            "risk_level": risk_level,
            "data_quality": data_quality,
            "quality_score": quality_score,
            "sentiment": sentiment,
            "conditions": conditions,
            "flags": flags,
            "forms_completed": int(getattr(person, "forms_completed_count", 0) or 1),
            "last_update": timezone.now().isoformat(),
        })

    payload = {
        "generated_at": timezone.now().isoformat(),
        "source": "database_fallback",
        "people_requested": len(people),
        "people": people,
    }

    if people:
        try:
            INTELLIGENCE_FILE.parent.mkdir(parents=True, exist_ok=True)
            INTELLIGENCE_FILE.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        except Exception:
            pass

    return people, payload


def _aggregate_points(people):
    groups = {}
    total_people = 0
    positive_people = 0
    negative_people = 0
    good_quality = 0
    weak_quality = 0
    health_sum = 0
    quality_sum = 0
    critical_people = 0
    state_counts = Counter()

    for row in people:
        lat = _safe_float(row.get("lat"))
        lng = _safe_float(row.get("lng"))
        if lat is None or lng is None:
            continue
        state = row.get("state") or "Unknown state"
        district = row.get("district") or "Unknown district"
        place = row.get("place") or row.get("village") or "Unknown place"
        key = f"{state}|{district}|{place}"
        group = groups.setdefault(key, {
            "label": f"{place}, {district}",
            "state": state,
            "district": district,
            "place": place,
            "lat_sum": 0.0,
            "lng_sum": 0.0,
            "people": 0,
            "forms": 0,
            "positive": 0,
            "negative": 0,
            "healthy": 0,
            "followup": 0,
            "risk": 0,
            "critical": 0,
            "quality_good": 0,
            "quality_review": 0,
            "quality_bad": 0,
            "health_sum": 0,
            "quality_sum": 0,
            "conditions": Counter(),
            "flags": Counter(),
            "latest": [],
        })
        health_score = int(row.get("health_score") or 0)
        quality_score = int(row.get("quality_score") or 0)
        status = row.get("health_status") or "Unknown"
        data_quality = row.get("data_quality") or "Review"
        sentiment = row.get("sentiment") or "Negative"

        group["lat_sum"] += lat
        group["lng_sum"] += lng
        group["people"] += 1
        group["forms"] += int(row.get("forms_completed") or 1)
        group["health_sum"] += health_score
        group["quality_sum"] += quality_score
        group["positive"] += 1 if sentiment == "Positive" else 0
        group["negative"] += 1 if sentiment != "Positive" else 0
        group["healthy"] += 1 if status == "Healthy" else 0
        group["followup"] += 1 if status == "Needs follow-up" else 0
        group["risk"] += 1 if status == "At risk" else 0
        group["critical"] += 1 if status == "Critical" else 0
        group["quality_good"] += 1 if data_quality == "Good" else 0
        group["quality_review"] += 1 if data_quality == "Review" else 0
        group["quality_bad"] += 1 if data_quality == "Bad" else 0
        group["conditions"].update(row.get("conditions") or [])
        group["flags"].update(row.get("flags") or [])
        if len(group["latest"]) < 12:
            group["latest"].append({
                "code": row.get("person_code") or "",
                "name": row.get("full_name") or "Unknown person",
                "age": row.get("age") or "",
                "health": status,
                "healthScore": health_score,
                "quality": data_quality,
                "qualityScore": quality_score,
                "sentiment": sentiment,
                "risk": row.get("risk_level") or "",
                "conditions": row.get("conditions") or [],
                "flags": row.get("flags") or [],
            })

        total_people += 1
        positive_people += 1 if sentiment == "Positive" else 0
        negative_people += 1 if sentiment != "Positive" else 0
        good_quality += 1 if data_quality == "Good" else 0
        weak_quality += 1 if data_quality == "Bad" else 0
        critical_people += 1 if status == "Critical" else 0
        health_sum += health_score
        quality_sum += quality_score
        state_counts[state] += 1

    points = []
    for group in groups.values():
        people_count = max(1, group["people"])
        avg_health = round(group["health_sum"] / people_count, 1)
        avg_quality = round(group["quality_sum"] / people_count, 1)
        negative_rate = group["negative"] / people_count
        bad_quality_rate = group["quality_bad"] / people_count
        if group["critical"] or avg_health < 52 or negative_rate >= 0.45:
            status = "critical" if group["critical"] else "negative"
        elif bad_quality_rate >= 0.18 or avg_quality < 70 or group["risk"]:
            status = "warning"
        else:
            status = "positive"
        points.append({
            "label": group["label"],
            "state": group["state"],
            "district": group["district"],
            "place": group["place"],
            "lat": round(group["lat_sum"] / people_count, 6),
            "lng": round(group["lng_sum"] / people_count, 6),
            "people": group["people"],
            "forms": group["forms"],
            "positive": group["positive"],
            "negative": group["negative"],
            "healthy": group["healthy"],
            "followup": group["followup"],
            "risk": group["risk"],
            "critical": group["critical"],
            "qualityGood": group["quality_good"],
            "qualityReview": group["quality_review"],
            "qualityBad": group["quality_bad"],
            "avgHealth": avg_health,
            "avgQuality": avg_quality,
            "status": status,
            "topConditions": [name for name, _count in group["conditions"].most_common(5)],
            "topFlags": [name for name, _count in group["flags"].most_common(5)],
            "latest": group["latest"],
        })

    points.sort(key=lambda item: (item["status"] != "critical", item["negative"] * -1, item["people"] * -1))
    stats = {
        "locations": len(points),
        "people": total_people,
        "positive": positive_people,
        "negative": negative_people,
        "goodQuality": good_quality,
        "weakQuality": weak_quality,
        "critical": critical_people,
        "avgHealth": round(health_sum / total_people, 1) if total_people else 0,
        "avgQuality": round(quality_sum / total_people, 1) if total_people else 0,
        "states": len(state_counts),
        "topStates": state_counts.most_common(7),
    }
    return points, stats


def _build_content(points, stats, generated_at):
    points_json = json.dumps(points, ensure_ascii=False).replace("</", "<\\/")
    top_states = "".join(
        f"<span class=\"intel-chip\">{state}: {count:,}</span>"
        for state, count in stats.get("topStates", [])
    )
    content = """
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
    <style>
      .india-intel-page {
        --ink:#122f34;
        --muted:#5e747a;
        --line:#d8e5e5;
        --teal:#008b8b;
        --green:#16a34a;
        --amber:#d97706;
        --red:#dc2626;
        --blue:#2563eb;
      }
      .intel-head {
        display:flex;
        justify-content:space-between;
        gap:16px;
        align-items:flex-end;
        margin-bottom:12px;
      }
      .intel-head h2 { margin:0; color:var(--ink); }
      .intel-head p { margin:4px 0 0; color:var(--muted); max-width:820px; }
      .intel-kpis {
        display:grid;
        grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
        gap:10px;
        margin-bottom:12px;
      }
      .intel-kpi {
        background:#fff;
        border:1px solid var(--line);
        border-radius:8px;
        padding:11px 12px;
      }
      .intel-kpi b { display:block; color:var(--ink); font-size:22px; line-height:1.1; }
      .intel-kpi span { display:block; color:var(--muted); font-size:12px; margin-top:3px; }
      .intel-map-shell {
        position:relative;
        min-height:740px;
        height:min(84vh,920px);
        border:1px solid var(--line);
        border-radius:10px;
        overflow:hidden;
        background:#dff3f6;
        box-shadow:0 10px 35px rgba(18,47,52,.08);
      }
      #indiaIntelMap { position:absolute; inset:0; z-index:1; }
      .intel-toolbar {
        position:absolute;
        z-index:420;
        left:14px;
        top:14px;
        display:flex;
        gap:8px;
        flex-wrap:wrap;
        max-width:calc(100% - 430px);
      }
      .intel-toolbar input,
      .intel-toolbar select,
      .intel-toolbar button {
        height:38px;
        border:1px solid rgba(15,61,64,.16);
        background:#fff;
        color:var(--ink);
        border-radius:8px;
        padding:0 12px;
        font:inherit;
        box-shadow:0 8px 22px rgba(15,44,48,.12);
      }
      .intel-toolbar input { width:280px; }
      .intel-toolbar button { font-weight:800; cursor:pointer; }
      .intel-toolbar button.primary { background:var(--teal); color:#fff; border-color:var(--teal); }
      .intel-panel {
        position:absolute;
        z-index:420;
        right:14px;
        top:14px;
        width:min(390px,calc(100% - 28px));
        max-height:calc(100% - 28px);
        overflow:auto;
        background:rgba(255,255,255,.97);
        border:1px solid rgba(15,61,64,.14);
        border-radius:10px;
        box-shadow:0 18px 50px rgba(15,44,48,.18);
        backdrop-filter:blur(10px);
      }
      .intel-panel-inner { padding:14px; }
      .intel-panel h3 { margin:0 0 8px; color:var(--ink); }
      .intel-panel p { margin:7px 0; }
      .intel-chip {
        display:inline-block;
        border-radius:999px;
        background:#eef7f7;
        color:#245f63;
        padding:3px 8px;
        font-size:11px;
        margin:5px 5px 0 0;
        font-weight:700;
      }
      .intel-chip.positive { background:#dcfce7; color:#166534; }
      .intel-chip.warning { background:#fef3c7; color:#92400e; }
      .intel-chip.negative,
      .intel-chip.critical { background:#fee2e2; color:#991b1b; }
      .intel-row {
        border-top:1px solid #edf2f2;
        padding:10px 0;
        cursor:pointer;
      }
      .intel-row:hover {
        background:#f6fbfb;
        margin-left:-8px;
        margin-right:-8px;
        padding-left:8px;
        padding-right:8px;
        border-radius:8px;
      }
      .intel-meter {
        height:8px;
        border-radius:999px;
        background:#e8eeee;
        overflow:hidden;
        margin:6px 0 10px;
      }
      .intel-meter span { display:block; height:100%; border-radius:999px; }
      .intel-marker {
        width:36px;
        height:36px;
        border-radius:50% 50% 50% 12px;
        transform:rotate(-45deg);
        border:3px solid #fff;
        box-shadow:0 8px 22px rgba(0,0,0,.28);
        display:flex;
        align-items:center;
        justify-content:center;
      }
      .intel-marker span {
        transform:rotate(45deg);
        color:#fff;
        font-size:11px;
        font-weight:900;
      }
      .intel-marker.positive { background:linear-gradient(135deg,#16a34a,#22c55e); }
      .intel-marker.warning { background:linear-gradient(135deg,#d97706,#f59e0b); }
      .intel-marker.negative { background:linear-gradient(135deg,#dc2626,#ef4444); }
      .intel-marker.critical { background:linear-gradient(135deg,#7f1d1d,#dc2626); }
      .intel-marker.selected { box-shadow:0 0 0 7px rgba(0,139,139,.22),0 10px 26px rgba(0,0,0,.32); }
      .intel-status {
        position:absolute;
        z-index:420;
        left:14px;
        bottom:14px;
        background:rgba(255,255,255,.94);
        border:1px solid rgba(15,61,64,.12);
        border-radius:8px;
        box-shadow:0 10px 26px rgba(15,44,48,.14);
        color:var(--muted);
        padding:8px 10px;
        font-size:12px;
      }
      .leaflet-control-zoom,
      .leaflet-control-layers { box-shadow:0 8px 22px rgba(15,44,48,.16) !important; }
      @media(max-width:1050px) {
        .intel-map-shell { min-height:780px; }
        .intel-toolbar { max-width:calc(100% - 28px); right:14px; }
        .intel-panel {
          top:auto;
          left:14px;
          right:14px;
          bottom:14px;
          width:auto;
          max-height:330px;
        }
        .intel-status { display:none; }
      }
      @media(max-width:650px) {
        .intel-head { display:block; }
        .intel-map-shell { min-height:720px; height:78vh; }
        .intel-toolbar input,
        .intel-toolbar select,
        .intel-toolbar button { width:100%; }
      }
    </style>

    <div class="india-intel-page">
      <section class="intel-head">
        <div>
          <h2>India People Intelligence Map</h2>
          <p>20,000 demo people across India, colored by health signal and data quality. Click any area to inspect positive/negative status, weak data, high-risk cases, and sample people.</p>
        </div>
      </section>
      <div class="intel-kpis">
        <div class="intel-kpi"><b>__PEOPLE__</b><span>People loaded</span></div>
        <div class="intel-kpi"><b>__LOCATIONS__</b><span>India locations</span></div>
        <div class="intel-kpi"><b>__POSITIVE__</b><span>Positive health/data</span></div>
        <div class="intel-kpi"><b>__NEGATIVE__</b><span>Negative or follow-up</span></div>
        <div class="intel-kpi"><b>__GOODQUALITY__</b><span>Good data quality</span></div>
        <div class="intel-kpi"><b>__WEAKQUALITY__</b><span>Bad data quality</span></div>
        <div class="intel-kpi"><b>__AVGHEALTH__</b><span>Average health score</span></div>
        <div class="intel-kpi"><b>__STATES__</b><span>States and UTs</span></div>
      </div>

      <section class="intel-map-shell">
        <div id="indiaIntelMap"></div>
        <div class="intel-toolbar">
          <input id="intelSearch" placeholder="Search state, district, place, person">
          <select id="intelSignal">
            <option value="all">All signals</option>
            <option value="positive">Positive areas</option>
            <option value="warning">Needs review</option>
            <option value="negative">Negative areas</option>
            <option value="critical">Critical areas</option>
            <option value="bad-quality">Bad data quality</option>
          </select>
          <button type="button" onclick="fitIndia()">Full India</button>
          <button type="button" class="primary" onclick="fitData()">Fit Data</button>
        </div>
        <aside class="intel-panel">
          <div class="intel-panel-inner">
            <div id="intelDetails"></div>
            <h3>Top State Coverage</h3>
            <div>__TOPSTATES__</div>
            <h3 style="margin-top:14px;">Areas</h3>
            <div id="intelList"></div>
          </div>
        </aside>
        <div class="intel-status" id="intelStatus">Map ready. Use mouse wheel, trackpad, or touch pinch to zoom.</div>
      </section>
    </div>

    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
      const intelPoints = __POINTS_JSON__;
      const indiaBoundsLatLng = [[6.4, 67.0], [37.5, 98.8]];
      let intelMap = null;
      let markerLayer = null;
      let selectedLabel = intelPoints[0] ? intelPoints[0].label : null;
      const markersByLabel = new Map();

      function esc(value) {
        return String(value == null ? "" : value).replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;","'":"&#39;"}[ch]));
      }
      function statusColor(status) {
        if (status === "positive") return "#16a34a";
        if (status === "warning") return "#d97706";
        if (status === "negative") return "#dc2626";
        return "#7f1d1d";
      }
      function filteredPoints() {
        const q = (document.getElementById("intelSearch").value || "").trim().toLowerCase();
        const signal = document.getElementById("intelSignal").value;
        return intelPoints.filter(point => {
          const signalOk =
            signal === "all" ||
            point.status === signal ||
            (signal === "bad-quality" && point.qualityBad > 0);
          const sample = (point.latest || []).map(row => `${row.name} ${row.code} ${row.health} ${row.quality}`).join(" ");
          const hay = [
            point.label, point.state, point.district, point.place, point.status,
            ...(point.topConditions || []), ...(point.topFlags || []), sample
          ].join(" ").toLowerCase();
          return signalOk && (!q || hay.includes(q));
        });
      }
      function makeIcon(point, selected) {
        const size = selected ? 44 : 36;
        const count = point.people > 999 ? `${Math.round(point.people / 1000)}k` : String(point.people);
        return L.divIcon({
          className:"",
          html:`<div class="intel-marker ${point.status} ${selected ? "selected" : ""}"><span>${count}</span></div>`,
          iconSize:[size,size],
          iconAnchor:[size / 2, size],
          popupAnchor:[0, -size + 4]
        });
      }
      function meter(label, value, color) {
        const width = Math.max(0, Math.min(100, Number(value) || 0));
        return `<p><b>${label}:</b> ${width.toFixed(1)}</p><div class="intel-meter"><span style="width:${width}%;background:${color};"></span></div>`;
      }
      function renderDetails(point) {
        const box = document.getElementById("intelDetails");
        if (!point) {
          box.innerHTML = `<h3>No Area Selected</h3><p>Run the India intelligence seeder or change filters to see data.</p>`;
          return;
        }
        const people = (point.latest || []).map(row => `
          <div class="intel-row">
            <b>${esc(row.name)}</b> <span class="intel-chip ${row.sentiment === "Positive" ? "positive" : "negative"}">${esc(row.sentiment)}</span><br>
            <span>${esc(row.code)} | Age ${esc(row.age)} | ${esc(row.health)} (${row.healthScore})</span><br>
            <small>Quality: ${esc(row.quality)} (${row.qualityScore}) | Risk: ${esc(row.risk)}</small><br>
            ${(row.conditions || []).slice(0, 3).map(item => `<span class="intel-chip">${esc(item)}</span>`).join("")}
            ${(row.flags || []).slice(0, 2).map(item => `<span class="intel-chip warning">${esc(item)}</span>`).join("")}
          </div>
        `).join("");
        box.innerHTML = `
          <h3>${esc(point.label)}</h3>
          <span class="intel-chip ${point.status}">${esc(point.status.toUpperCase())}</span>
          <span class="intel-chip">${esc(point.state)}</span>
          <p><b>People:</b> ${point.people.toLocaleString()} | <b>Linked forms:</b> ${point.forms.toLocaleString()}</p>
          <p><b>Positive:</b> ${point.positive.toLocaleString()} | <b>Negative:</b> ${point.negative.toLocaleString()}</p>
          <p><b>Healthy:</b> ${point.healthy.toLocaleString()} | <b>Follow-up:</b> ${point.followup.toLocaleString()} | <b>At risk:</b> ${point.risk.toLocaleString()} | <b>Critical:</b> ${point.critical.toLocaleString()}</p>
          <p><b>Good data:</b> ${point.qualityGood.toLocaleString()} | <b>Review:</b> ${point.qualityReview.toLocaleString()} | <b>Bad:</b> ${point.qualityBad.toLocaleString()}</p>
          ${meter("Average health score", point.avgHealth, statusColor(point.status))}
          ${meter("Average data quality", point.avgQuality, point.avgQuality >= 80 ? "#16a34a" : point.avgQuality >= 65 ? "#d97706" : "#dc2626")}
          <p><b>Top conditions:</b><br>${(point.topConditions || []).map(esc).join("<br>") || "No concerns"}</p>
          <p><b>Data flags:</b><br>${(point.topFlags || []).map(esc).join("<br>") || "No major flags"}</p>
          <h3>Sample People</h3>
          ${people || "<p>No sample people available.</p>"}
        `;
      }
      function renderList(rows) {
        document.getElementById("intelList").innerHTML = rows.slice(0, 42).map(point => `
          <div class="intel-row" onclick="selectArea(${JSON.stringify(point.label)}, true)">
            <b>${esc(point.label)}</b><br>
            <span class="intel-chip ${point.status}">${esc(point.status)}</span>
            <span class="intel-chip">${point.people.toLocaleString()} people</span>
            <span class="intel-chip">${point.negative.toLocaleString()} negative</span>
            <span class="intel-chip warning">${point.qualityBad.toLocaleString()} bad data</span>
          </div>
        `).join("") || `<p>No areas match this filter.</p>`;
      }
      function updateStatus(rows) {
        document.getElementById("intelStatus").textContent = rows.length
          ? `${rows.length} areas shown from 20,000 people. Click a marker for health and data quality.`
          : "No areas match this filter.";
      }
      function selectArea(label, zoomToPoint=false) {
        selectedLabel = label;
        renderMarkers(false);
        const rows = filteredPoints();
        const selected = rows.find(point => point.label === selectedLabel) || rows[0] || null;
        renderDetails(selected);
        if (zoomToPoint && selected && intelMap) {
          intelMap.flyTo([selected.lat, selected.lng], Math.max(intelMap.getZoom(), 9), { duration:.7 });
          const marker = markersByLabel.get(selected.label);
          if (marker) marker.openPopup();
        }
      }
      function renderMarkers(resetSelection=true) {
        const rows = filteredPoints();
        if (resetSelection && rows.length && !rows.some(point => point.label === selectedLabel)) {
          selectedLabel = rows[0].label;
        }
        markersByLabel.clear();
        if (markerLayer) markerLayer.clearLayers();
        rows.forEach(point => {
          const selected = selectedLabel === point.label;
          const marker = L.marker([point.lat, point.lng], {
            icon:makeIcon(point, selected),
            title:point.label,
            keyboard:true
          });
          marker.bindPopup(`
            <b>${esc(point.label)}</b><br>
            ${point.people.toLocaleString()} people<br>
            ${point.positive.toLocaleString()} positive / ${point.negative.toLocaleString()} negative<br>
            Health ${point.avgHealth} | Quality ${point.avgQuality}
          `);
          marker.on("click", () => selectArea(point.label, false));
          marker.addTo(markerLayer);
          markersByLabel.set(point.label, marker);
        });
        const selected = rows.find(point => point.label === selectedLabel) || rows[0] || null;
        renderDetails(selected);
        renderList(rows);
        updateStatus(rows);
      }
      function fitIndia() {
        if (intelMap) intelMap.fitBounds(indiaBoundsLatLng, { padding:[24,24], animate:true });
      }
      function fitData() {
        if (!intelMap) return;
        const rows = filteredPoints();
        if (!rows.length) return fitIndia();
        const bounds = L.latLngBounds(rows.map(point => [point.lat, point.lng]));
        intelMap.fitBounds(bounds, { padding:[80,80], maxZoom:11, animate:true });
      }
      function initMap() {
        if (!window.L) {
          document.getElementById("intelStatus").textContent = "Map library did not load. Internet is needed for live tiles.";
          renderDetails(intelPoints[0] || null);
          renderList(intelPoints);
          return;
        }
        intelMap = L.map("indiaIntelMap", {
          zoomControl:false,
          minZoom:4,
          maxZoom:18,
          maxBounds:[[4.5,63.8],[39.5,101.5]],
          maxBoundsViscosity:.55,
          preferCanvas:true
        });
        L.control.zoom({ position:"bottomleft" }).addTo(intelMap);
        const street = L.tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
          maxZoom:20,
          attribution:"&copy; OpenStreetMap contributors &copy; CARTO"
        });
        const clean = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
          maxZoom:19,
          attribution:"&copy; OpenStreetMap contributors"
        });
        const satellite = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
          maxZoom:19,
          attribution:"Tiles &copy; Esri"
        });
        street.addTo(intelMap);
        L.control.layers({
          "Premium Street": street,
          "Clean Street": clean,
          "Satellite": satellite
        }, null, { position:"topright" }).addTo(intelMap);
        markerLayer = L.layerGroup().addTo(intelMap);
        fitIndia();
        renderMarkers();
        setTimeout(() => intelMap.invalidateSize(), 200);
      }
      document.getElementById("intelSearch").addEventListener("input", () => renderMarkers());
      document.getElementById("intelSignal").addEventListener("change", () => renderMarkers());
      initMap();
      window.addEventListener("resize", () => {
        if (intelMap) intelMap.invalidateSize();
      });
    </script>
    """
    replacements = {
        "__POINTS_JSON__": points_json,
        "__PEOPLE__": f"{stats.get('people', 0):,}",
        "__LOCATIONS__": f"{stats.get('locations', 0):,}",
        "__POSITIVE__": f"{stats.get('positive', 0):,}",
        "__NEGATIVE__": f"{stats.get('negative', 0):,}",
        "__GOODQUALITY__": f"{stats.get('goodQuality', 0):,}",
        "__WEAKQUALITY__": f"{stats.get('weakQuality', 0):,}",
        "__AVGHEALTH__": f"{stats.get('avgHealth', 0):,}",
        "__STATES__": f"{stats.get('states', 0):,}",
        "__TOPSTATES__": top_states or "<span class=\"intel-chip\">No state data yet</span>",
        "__GENERATED_AT__": generated_at or "",
    }
    for token, value in replacements.items():
        content = content.replace(token, str(value))
    return content


def build_india_intelligence_map_view(can_view_registry, page_renderer):
    def person_registry_geospatial_map_ui(request):
        from django.http import HttpResponse, HttpResponseForbidden

        if not request.user.is_authenticated or not can_view_registry(request.user):
            return HttpResponseForbidden("Permission denied")

        people, payload = _load_people()
        points, stats = _aggregate_points(people)
        content = _build_content(points, stats, payload.get("generated_at"))
        return HttpResponse(page_renderer(
            "India People Intelligence Map",
            "Health, data quality, and positive/negative people coverage",
            "map",
            content,
        ))

    return person_registry_geospatial_map_ui
