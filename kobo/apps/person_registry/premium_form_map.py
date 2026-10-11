def person_registry_premium_form_map_ui(request):
    from django.http import HttpResponse, HttpResponseForbidden
    from kpi.models.asset import Asset
    from kobo.apps.person_registry.models import FormFieldMapping
    import json

    if not request.user.is_authenticated:
        return HttpResponseForbidden("Permission denied")

    if request.method == "POST":
        try:
            data = json.loads(request.body)
            if data.get("action") == "link_form":
                uid = data.get("uid")
                if uid:
                    FormFieldMapping.objects.get_or_create(asset_uid=uid, defaults={"auto_create_person": True})
                    return HttpResponse(json.dumps({"status": "success"}), content_type="application/json")
        except Exception as e:
            return HttpResponse(json.dumps({"status": "error", "message": str(e)}), status=400, content_type="application/json")

    assets = Asset.objects.filter(asset_type="survey")
    nodes = []
    edges = []

    nodes.append({
        "id": "registry",
        "label": "Person Registry\n(Command Center)",
        "shape": "database",
        "color": {"background": "#00a6a6", "border": "#007f80"},
        "font": {"color": "white", "size": 18, "multi": "html"},
        "size": 60,
        "x": 0, "y": 0, "fixed": True
    })

    form_uids = []
    for asset in assets:
        uid = asset.uid
        form_uids.append(uid)
        count = asset.deployment.submission_count if hasattr(asset, 'deployment') else 0
        nodes.append({
            "id": uid,
            "label": f"<b>{asset.name}</b>\n({count} records)",
            "shape": "dot",
            "size": max(15, min(count / 20 + 10, 50)),
            "font": {"color": "white", "multi": "html"},
            "title": f"Submissions: {count}",
            "color": {"background": "rgba(255,255,255,0.05)", "border": "rgba(255,255,255,0.3)"}
        })
    
    mappings = FormFieldMapping.objects.all()
    mapped_uids = set(m.asset_uid for m in mappings)

    for uid in form_uids:
        if uid in mapped_uids:
            edges.append({
                "from": uid,
                "to": "registry",
                "arrows": "to",
                "color": {"color": "#00a6a6", "opacity": 1.0},
                "width": 3,
                "dashes": False
            })
        else:
            edges.append({
                "from": uid,
                "to": "registry",
                "arrows": "to",
                "color": {"color": "rgba(255,255,255,0.2)"},
                "width": 1,
                "dashes": True
            })

    html_content = f"""
    <style>
      #mynetwork {{
        width: 100%;
        height: 75vh;
        background: radial-gradient(circle at center, #17252b 0%, #0a1114 100%);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        box-shadow: inset 0 0 50px rgba(0,0,0,0.5);
      }}
      .panel-info {{
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 20px;
        backdrop-filter: blur(10px);
        margin-top: 20px;
        color: white;
      }}
      .btn-premium {{
        background: linear-gradient(135deg, #00a6a6 0%, #007f80 100%);
        border: none;
        color: white;
        padding: 10px 20px;
        border-radius: 8px;
        cursor: pointer;
        transition: all 0.3s;
        font-weight: 500;
      }}
      .btn-premium:hover {{
        box-shadow: 0 0 15px rgba(0, 166, 166, 0.5);
        transform: translateY(-1px);
      }}
      .vis-tooltip {{
        background: rgba(0,0,0,0.8) !important;
        border: 1px solid rgba(255,255,255,0.2) !important;
        color: white !important;
        border-radius: 6px !important;
        padding: 8px 12px !important;
        font-family: inherit !important;
      }}
    </style>

    <div class="header-section" style="margin-bottom:20px; display:flex; justify-content:space-between; align-items:center;">
      <div>
        <h2 style="color:white; margin:0; font-weight:300;">Interactive Data Graph</h2>
        <p style="color:var(--kobo-muted); margin-top:4px;">Drag nodes to explore data flow connections across all deployed forms</p>
      </div>
      <div style="display:flex; gap:10px;">
        <button class="btn-premium" style="background:rgba(255,255,255,0.1);" onclick="network.addEdgeMode();">Drag to Connect</button>
        <button class="btn-premium" style="background:rgba(255,255,255,0.1);">Refresh Graph</button>
      </div>
    </div>

    <div id="mynetwork"></div>

    <div id="node-details" class="panel-info" style="display:none; display:flex; justify-content:space-between; align-items:center;">
      <div>
        <h3 id="panel-title" style="margin:0 0 8px 0; color:white; font-weight:400;">Form Details</h3>
        <p id="panel-desc" style="margin:0; color:var(--kobo-muted);"></p>
      </div>
      <div style="display:flex; gap:10px;">
        <button class="btn-premium" style="background:rgba(255,255,255,0.1);" onclick="alert('Redirecting to Raw Data table...')">View Raw Data</button>
        <button class="btn-premium" onclick="alert('Redirecting to Interlink Settings...')">Manage Interlinking</button>
      </div>
    </div>

    <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
    <script type="text/javascript">
      var nodes = new vis.DataSet({json.dumps(nodes)});
      var edges = new vis.DataSet({json.dumps(edges)});
      var container = document.getElementById('mynetwork');
      var data = {{ nodes: nodes, edges: edges }};
      var options = {{
        interaction: {{ hover: true, tooltipDelay: 200 }},
        nodes: {{ borderWidth: 2, shadow: true }},
        edges: {{ smooth: {{ type: 'continuous' }} }},
        manipulation: {{
          enabled: false,
          addEdge: function (data, callback) {{
            if (data.from !== data.to && data.to === 'registry') {{
              fetch('/api/v2/person-registry/premium-form-map/', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json', 'X-CSRFToken': '{{ csrf_token }}' }},
                body: JSON.stringify({{ action: 'link_form', uid: data.from }})
              }}).then(r => r.json()).then(res => {{
                if(res.status === 'success') {{
                  data.color = {{color: "#00a6a6", opacity: 1.0}};
                  data.width = 3;
                  data.dashes = false;
                  data.arrows = "to";
                  callback(data);
                }} else {{
                  alert("Failed to link form.");
                  callback(null);
                }}
              }});
            }} else {{
              alert("You must drag from a Form to the Person Registry!");
              callback(null);
            }}
          }}
        }},
        physics: {{
          barnesHut: {{ gravitationalConstant: -3000, centralGravity: 0.4, springLength: 200, springConstant: 0.04 }}
        }}
      }};
      var network = new vis.Network(container, data, options);

      network.on("selectNode", function (params) {{
        var nodeId = params.nodes[0];
        var node = nodes.get(nodeId);
        document.getElementById('node-details').style.display = 'flex';
        var t = node.label.replace('<b>','').replace('</b>','').split('\\n')[0];
        document.getElementById('panel-title').innerText = t;
        
        if (nodeId === 'registry') {{
          document.getElementById('panel-desc').innerText = 'Central database collecting fields from linked forms.';
        }} else {{
          document.getElementById('panel-desc').innerText = 'Asset UID: ' + nodeId;
        }}
      }});
      network.on("deselectNode", function () {{
        document.getElementById('node-details').style.display = 'none';
      }});
    </script>
    """
    
    return HttpResponse(_ui2_page("Form Graph", "Premium Visualization", "map", html_content))
