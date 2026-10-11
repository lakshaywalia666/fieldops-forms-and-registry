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
            action = data.get("action")
            if action == "link_form_to_registry":
                uid = data.get("uid")
                if uid:
                    FormFieldMapping.objects.get_or_create(asset_uid=uid, defaults={"auto_create_person": True})
                    return HttpResponse(json.dumps({"status": "success"}), content_type="application/json")
            
            elif action == "link_form_to_form":
                from_uid = data.get("from_uid")
                to_uid = data.get("to_uid")
                if from_uid and to_uid:
                    asset = Asset.objects.get(uid=from_uid)
                    meta = asset.settings or {}
                    links = meta.get("workflow_links", [])
                    if to_uid not in links:
                        links.append(to_uid)
                    meta["workflow_links"] = links
                    meta["in_workflow_graph"] = True
                    asset.settings = meta
                    asset.save(update_fields=["settings"])
                    # Also mark the target as in graph
                    target = Asset.objects.get(uid=to_uid)
                    tmeta = target.settings or {}
                    tmeta["in_workflow_graph"] = True
                    target.settings = tmeta
                    target.save(update_fields=["settings"])
                    return HttpResponse(json.dumps({"status": "success"}), content_type="application/json")

            elif action == "add_to_canvas":
                uid = data.get("uid")
                if uid:
                    asset = Asset.objects.get(uid=uid)
                    meta = asset.settings or {}
                    meta["in_workflow_graph"] = True
                    asset.settings = meta
                    asset.save(update_fields=["settings"])
                    return HttpResponse(json.dumps({"status": "success"}), content_type="application/json")
                    
        except Exception as e:
            return HttpResponse(json.dumps({"status": "error", "message": str(e)}), status=400, content_type="application/json")

    assets = Asset.objects.filter(asset_type="survey")
    mappings = FormFieldMapping.objects.all()
    mapped_uids = set(m.asset_uid for m in mappings)

    nodes = []
    edges = []
    palette_forms = []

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
    
    # Determine which forms are connected/in graph vs palette
    for asset in assets:
        uid = asset.uid
        meta = asset.settings or {}
        links = meta.get("workflow_links", [])
        in_graph = meta.get("in_workflow_graph", False)
        
        is_connected = uid in mapped_uids or len(links) > 0 or in_graph
        # We also need to check if ANY form links TO this form
        if not is_connected:
            for other in assets:
                if uid in (other.settings or {}).get("workflow_links", []):
                    is_connected = True
                    break

        count = asset.deployment.submission_count if hasattr(asset, 'deployment') else 0
        
        node_data = {
            "id": uid,
            "label": f"<b>{asset.name}</b>\n({count} records)",
            "shape": "dot",
            "size": max(15, min(count / 20 + 10, 50)),
            "font": {"color": "white", "multi": "html"},
            "title": f"Submissions: {count}",
            "color": {"background": "rgba(255,255,255,0.05)", "border": "rgba(255,255,255,0.3)"}
        }

        if is_connected:
            form_uids.append(uid)
            nodes.append(node_data)
        else:
            palette_forms.append({
                "uid": uid,
                "name": asset.name,
                "count": count
            })

    for asset in assets:
        uid = asset.uid
        if uid in form_uids:
            # Registry edge
            if uid in mapped_uids:
                edges.append({
                    "from": uid,
                    "to": "registry",
                    "arrows": "to",
                    "color": {"color": "#00a6a6", "opacity": 1.0},
                    "width": 3,
                    "dashes": False
                })
            
            # Form to Form edges
            meta = asset.settings or {}
            links = meta.get("workflow_links", [])
            for to_uid in links:
                if to_uid in form_uids:
                    edges.append({
                        "from": uid,
                        "to": to_uid,
                        "arrows": "to",
                        "color": {"color": "#e0a800", "opacity": 1.0},
                        "width": 2,
                        "dashes": False
                    })

    palette_html = ""
    for p in palette_forms:
        palette_html += f"""
        <div class="palette-item" draggable="true" ondragstart="dragStart(event)" data-uid="{p['uid']}" data-name="{p['name']}" data-count="{p['count']}">
            <strong>{p['name']}</strong><br>
            <small>{p['count']} submissions</small>
        </div>
        """

    html_content = f"""
    <style>
      .graph-container {{
        display: flex;
        gap: 20px;
        height: 75vh;
      }}
      .sidebar {{
        width: 300px;
        background: rgba(255,255,255,0.03);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 15px;
        display: flex;
        flex-direction: column;
        overflow-y: auto;
      }}
      #mynetwork {{
        flex: 1;
        background: radial-gradient(circle at center, #17252b 0%, #0a1114 100%);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        box-shadow: inset 0 0 50px rgba(0,0,0,0.5);
      }}
      .palette-item {{
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.2);
        padding: 12px;
        border-radius: 8px;
        margin-bottom: 10px;
        cursor: grab;
        color: white;
      }}
      .palette-item:active {{ cursor: grabbing; }}
      .btn-premium {{
        background: linear-gradient(135deg, #00a6a6 0%, #007f80 100%);
        border: none;
        color: white;
        padding: 10px 20px;
        border-radius: 8px;
        cursor: pointer;
        transition: all 0.3s;
        font-weight: 500;
        text-decoration: none;
        display: inline-block;
        text-align: center;
      }}
      .btn-premium:hover {{
        box-shadow: 0 0 15px rgba(0, 166, 166, 0.5);
        transform: translateY(-1px);
        color: white;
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
    </style>

    <div class="header-section" style="margin-bottom:20px; display:flex; justify-content:space-between; align-items:center;">
      <div>
        <h2 style="color:white; margin:0; font-weight:300;">Visual Workflow Builder</h2>
        <p style="color:var(--kobo-muted); margin-top:4px;">Drag forms onto the canvas and draw lines between them to build your pipeline.</p>
      </div>
      <div>
        <button class="btn-premium" style="background:rgba(255,255,255,0.1);" onclick="network.addEdgeMode();">Draw Connection Line</button>
      </div>
    </div>

    <div class="graph-container">
      <div class="sidebar">
        <h3 style="color:white; margin-top:0;">Available Forms</h3>
        <a href="/api/v2/person-registry/smart-form-designer/" class="btn-premium" style="margin-bottom:15px; width:100%; box-sizing:border-box;">+ Create New Form</a>
        <div id="palette-list">
          {palette_html}
          {'<p style="color:gray; font-size:12px;">All forms are currently in the graph!</p>' if not palette_html else ''}
        </div>
      </div>
      <div id="mynetwork" ondragover="allowDrop(event)" ondrop="drop(event)"></div>
    </div>

    <div id="node-details" class="panel-info" style="display:none; justify-content:space-between; align-items:center;">
      <div>
        <h3 id="panel-title" style="margin:0 0 8px 0; color:white; font-weight:400;">Form Details</h3>
        <p id="panel-desc" style="margin:0; color:var(--kobo-muted);"></p>
      </div>
      <div style="display:flex; gap:10px;">
        <button class="btn-premium" style="background:rgba(255,255,255,0.1);">View Raw Data</button>
        <button class="btn-premium">Manage Node</button>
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
          addEdge: function (edgeData, callback) {{
            if (edgeData.from === edgeData.to) {{
              alert("Cannot connect a form to itself!");
              callback(null);
              return;
            }}
            
            let action = 'link_form_to_form';
            let payload = {{ action: action, from_uid: edgeData.from, to_uid: edgeData.to }};
            
            if (edgeData.to === 'registry') {{
              action = 'link_form_to_registry';
              payload = {{ action: action, uid: edgeData.from }};
            }} else if (edgeData.from === 'registry') {{
              alert("Data flows INTO the registry, not OUT of it.");
              callback(null);
              return;
            }}

            fetch('/api/v2/person-registry/premium-form-map/', {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json', 'X-CSRFToken': '{get_token(request) if "get_token" in globals() else ""}' }},
              body: JSON.stringify(payload)
            }}).then(r => r.json()).then(res => {{
              if(res.status === 'success') {{
                if (action === 'link_form_to_registry') {{
                    edgeData.color = {{color: "#00a6a6", opacity: 1.0}};
                    edgeData.width = 3;
                }} else {{
                    edgeData.color = {{color: "#e0a800", opacity: 1.0}};
                    edgeData.width = 2;
                }}
                edgeData.dashes = false;
                edgeData.arrows = "to";
                callback(edgeData);
              }} else {{
                alert("Failed to link: " + res.message);
                callback(null);
              }}
            }});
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
        document.getElementById('panel-desc').innerText = 'Asset UID: ' + nodeId;
      }});
      network.on("deselectNode", function () {{
        document.getElementById('node-details').style.display = 'none';
      }});

      // Drag and Drop Logic
      function dragStart(ev) {{
        ev.dataTransfer.setData("uid", ev.target.getAttribute("data-uid"));
        ev.dataTransfer.setData("name", ev.target.getAttribute("data-name"));
        ev.dataTransfer.setData("count", ev.target.getAttribute("data-count"));
      }}
      function allowDrop(ev) {{
        ev.preventDefault();
      }}
      function drop(ev) {{
        ev.preventDefault();
        var uid = ev.dataTransfer.getData("uid");
        var name = ev.dataTransfer.getData("name");
        var count = parseInt(ev.dataTransfer.getData("count")) || 0;
        
        if (uid && !nodes.get(uid)) {{
          // Add to Vis.js
          var pos = network.DOMtoCanvas({{x: ev.clientX, y: ev.clientY}});
          nodes.add({{
            id: uid,
            label: "<b>" + name + "</b>\\n(" + count + " records)",
            shape: "dot",
            size: Math.max(15, Math.min(count / 20 + 10, 50)),
            font: {{color: "white", multi: "html"}},
            x: pos.x,
            y: pos.y,
            color: {{background: "rgba(255,255,255,0.05)", border: "rgba(255,255,255,0.3)"}}
          }});
          
          // Remove from sidebar
          document.querySelector(`[data-uid="${{uid}}"]`).remove();

          // Save to backend
          fetch('/api/v2/person-registry/premium-form-map/', {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json', 'X-CSRFToken': '{get_token(request) if "get_token" in globals() else ""}' }},
              body: JSON.stringify({{ action: 'add_to_canvas', uid: uid }})
          }});
        }}
      }}
    </script>
    """
    
    return HttpResponse(_ui2_page("Form Graph", "Premium Visualization", "map", html_content))
