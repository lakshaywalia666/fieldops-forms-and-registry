def person_registry_system_health_dashboard_ui(request):
    from django.http import HttpResponse, HttpResponseForbidden
    from django.db import connection
    from django.core.cache import cache
    from kpi.models.asset import Asset
    from kobo.apps.person_registry.models import Person, FormFieldMapping
    import os
    import requests
    from django.conf import settings
    
    if not request.user.is_authenticated:
        return HttpResponseForbidden("Permission denied")

    # Metrics Dictionary
    metrics = {
        "postgres": "error",
        "redis": "error",
        "mongo": "ok", # Default assumed OK if no explicit check
        "enketo": "error",
        "media": "error",
        "total_people": 0,
        "total_forms": 0,
        "mapped_forms": 0,
    }

    # 1. Postgres
    try:
        connection.ensure_connection()
        if connection.is_usable():
            metrics["postgres"] = "ok"
    except Exception:
        pass

    # 2. Redis
    try:
        cache.set("health_check", "1", timeout=1)
        if cache.get("health_check") == "1":
            metrics["redis"] = "ok"
    except Exception:
        pass
        
    # 3. Mongo
    try:
        from pymongo import MongoClient
        mongo_url = getattr(settings, 'MONGO_DB_URL', 'mongodb://mongo.CHANGE_ME_ON_RESTORE:27017/')
        client = MongoClient(mongo_url, serverSelectionTimeoutMS=500)
        client.admin.command('ping')
        metrics["mongo"] = "ok"
    except Exception:
        metrics["mongo"] = "error"

    # 4. Enketo
    try:
        # Ping the internal Docker service instead of the public URL to avoid port routing issues
        res = requests.get('http://enketo_express:8005/', timeout=2)
        if res.status_code < 500:
            metrics["enketo"] = "ok"
    except Exception:
        pass

    # 5. Features & Business Logic
    try:
        metrics["total_people"] = Person.objects.count()
        metrics["total_forms"] = Asset.objects.filter(asset_type="survey").count()
        metrics["mapped_forms"] = Asset.objects.filter(settings__in_workflow_graph=True).count()
        
        # We also count mappings
        direct_maps = FormFieldMapping.objects.count()
        if direct_maps > metrics["mapped_forms"]:
            metrics["mapped_forms"] = direct_maps
    except Exception:
        pass

    # 6. Media Engine
    try:
        if os.access("/srv/src/kobocat/media", os.W_OK) and os.access("/srv/src/kpi/media", os.W_OK):
            metrics["media"] = "ok"
    except Exception:
        pass

    def render_card(title, value, status, icon):
        color = "#10b981" if status == "ok" else "#ef4444"
        badge = "Operational" if status == "ok" else "Degraded / Offline"
        
        return f"""
        <div class="health-card">
            <div class="hc-icon" style="background: {color}22; color: {color};">
                <i class="fa {icon}"></i>
            </div>
            <div class="hc-info">
                <h3>{title}</h3>
                <p>{value}</p>
                <span class="hc-badge" style="background: {color}22; color: {color}; border: 1px solid {color};">{badge}</span>
            </div>
        </div>
        """

    def render_stat(title, value, subtitle, icon):
        return f"""
        <div class="stat-card">
            <div class="sc-icon"><i class="fa {icon}"></i></div>
            <div class="sc-info">
                <h3>{value}</h3>
                <p>{title}</p>
                <small>{subtitle}</small>
            </div>
        </div>
        """

    html_content = f"""
    <style>
        .health-dashboard {{
            padding: 20px;
            max-width: 1200px;
            margin: 0 auto;
        }}
        .hd-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 30px;
            border-bottom: 1px solid var(--kobo-line);
            padding-bottom: 20px;
        }}
        .hd-header h1 {{ margin: 0; color: var(--kobo-ink); font-size: 28px; font-weight: 600; }}
        .btn-refresh {{
            background: #0ea5e9;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.2s;
            text-decoration: none;
            display: inline-block;
        }}
        .btn-refresh:hover {{ background: #0284c7; transform: translateY(-1px); }}
        
        .section-title {{
            color: var(--kobo-gray);
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin: 30px 0 15px 0;
            font-weight: 600;
        }}

        .grid-infrastructure {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
        }}

        .health-card {{
            background: var(--glass-bg, white);
            border: 1px solid var(--kobo-line);
            border-radius: 12px;
            padding: 20px;
            display: flex;
            align-items: center;
            gap: 15px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.02);
            transition: transform 0.2s;
        }}
        .health-card:hover {{ transform: translateY(-2px); }}
        .hc-icon {{
            width: 50px;
            height: 50px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 24px;
        }}
        .hc-info h3 {{ margin: 0 0 5px 0; font-size: 16px; color: var(--kobo-ink); }}
        .hc-info p {{ margin: 0 0 10px 0; font-size: 13px; color: var(--kobo-gray); }}
        .hc-badge {{
            font-size: 11px;
            padding: 3px 8px;
            border-radius: 20px;
            font-weight: 600;
        }}

        .grid-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
        }}
        .stat-card {{
            background: linear-gradient(135deg, #1e293b, #0f172a);
            border-radius: 12px;
            padding: 25px;
            color: white;
            position: relative;
            overflow: hidden;
            box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1);
        }}
        .sc-icon {{
            position: absolute;
            right: -10px;
            bottom: -20px;
            font-size: 100px;
            color: rgba(255,255,255,0.05);
        }}
        .sc-info h3 {{ margin: 0; font-size: 42px; font-weight: 700; color: #38bdf8; }}
        .sc-info p {{ margin: 5px 0 0 0; font-size: 18px; font-weight: 600; }}
        .sc-info small {{ color: #94a3b8; font-size: 13px; display: block; margin-top: 10px; }}

    </style>

    <div class="health-dashboard">
        <div class="hd-header">
            <div>
                <h1>System Diagnostics</h1>
                <p style="color: var(--kobo-gray); margin: 5px 0 0 0;">Real-time health check for infrastructure and features</p>
            </div>
            <a href="#" onclick="location.reload()" class="btn-refresh"><i class="fa fa-refresh"></i> Run Diagnostics</a>
        </div>

        <div class="section-title">Core Infrastructure Status</div>
        <div class="grid-infrastructure">
            {render_card("PostgreSQL", "Primary Relational DB", metrics["postgres"], "fa-database")}
            {render_card("Redis Cache", "In-Memory Session & Queue", metrics["redis"], "fa-bolt")}
            {render_card("MongoDB", "Form Submissions Document Store", metrics["mongo"], "fa-leaf")}
            {render_card("Enketo Express", "Web Form Rendering Engine", metrics["enketo"], "fa-wpforms")}
            {render_card("Media Storage", "Attachment Read/Write Access", metrics["media"], "fa-hdd-o")}
        </div>

        <div class="section-title">Project Features & Connectivity</div>
        <div class="grid-stats">
            {render_stat("Total Identities", f"{metrics['total_people']:,}", "Indexed in Central Registry", "fa-users")}
            {render_stat("Forms Deployed", f"{metrics['total_forms']:,}", "Active data collection tools", "fa-file-text-o")}
            {render_stat("Interlinked Forms", f"{metrics['mapped_forms']:,}", "Forms feeding into the workflow graph", "fa-link")}
        </div>
    </div>
    """
    
    return HttpResponse(_ui2_page("System Health", "Diagnostics Dashboard", "kpi", html_content))
