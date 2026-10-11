# ============================================================
# ENTERPRISE FEATURE 1: FORM COMPONENT LIBRARY
# ============================================================
@login_required
@require_GET
def base_form_templates_ui(request):
    from django.http import HttpResponse, HttpResponseForbidden
    if not _can_view_registry(request.user):
        return HttpResponseForbidden("Permission denied")

    content = """
    <style>
      .component-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; margin-top: 20px; }
      .comp-card { border: 1px solid var(--kobo-line); border-radius: 12px; background: var(--glass-bg); padding: 16px; transition: transform 0.2s, box-shadow 0.2s; cursor: grab; }
      .comp-card:hover { transform: translateY(-4px); box-shadow: var(--glass-shadow); border-color: var(--kobo-teal); }
      .comp-header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--kobo-line); padding-bottom: 12px; margin-bottom: 12px; }
      .comp-header h3 { margin: 0; font-size: 16px; color: var(--kobo-ink); }
      .badge { background: rgba(0, 166, 166, 0.15); color: var(--kobo-teal); padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: bold; }
      .comp-body p { font-size: 13px; color: var(--kobo-muted); line-height: 1.4; margin-bottom: 16px; }
      .comp-footer { display: flex; gap: 8px; }
      .comp-footer button { flex: 1; padding: 8px; font-size: 12px; border-radius: 6px; border: 1px solid var(--kobo-line); background: transparent; color: var(--kobo-ink); cursor: pointer; transition: 0.2s; }
      .comp-footer button:hover { background: var(--kobo-teal); color: white; border-color: var(--kobo-teal); }
      
      .toolbar { display: flex; gap: 12px; margin-bottom: 24px; }
      .toolbar input { flex: 1; padding: 12px; border-radius: 8px; border: 1px solid var(--kobo-line); background: var(--kobo-panel); color: var(--kobo-ink); }
      .toolbar button { padding: 0 20px; border-radius: 8px; background: linear-gradient(135deg, var(--kobo-teal), var(--kobo-indigo)); color: white; border: none; font-weight: bold; cursor: pointer; }
    </style>

    <section class="hero">
      <h2>Form Component Library</h2>
      <p>Drag and drop pre-approved, standardized XLSForm question blocks into your new projects.</p>
    </section>

    <div class="toolbar">
      <input type="text" placeholder="Search components (e.g. Demographics, Health, GPS)...">
      <button>+ Upload Component</button>
    </div>

    <div class="component-grid">
      <div class="comp-card" draggable="true">
        <div class="comp-header">
          <h3>Standard Demographics</h3>
          <span class="badge">Verified</span>
        </div>
        <div class="comp-body">
          <p>Standardized block collecting Age, Gender, Education Level, and Marital Status. Uses standard WHO age brackets.</p>
        </div>
        <div class="comp-footer">
          <button>Preview Block</button>
          <button>Copy to Clipboard</button>
        </div>
      </div>
      
      <div class="comp-card" draggable="true">
        <div class="comp-header">
          <h3>Cascading Village List</h3>
          <span class="badge">Dynamic</span>
        </div>
        <div class="comp-body">
          <p>A massive 500-item cascading select block mapping Region -> District -> Village for the Northern Territory.</p>
        </div>
        <div class="comp-footer">
          <button>Preview Block</button>
          <button>Copy to Clipboard</button>
        </div>
      </div>

      <div class="comp-card" draggable="true">
        <div class="comp-header">
          <h3>GPS & Polygon Map</h3>
          <span class="badge">Geo</span>
        </div>
        <div class="comp-body">
          <p>Collects a single GPS point and a polygon trace of a farm boundary with built-in validation for max area.</p>
        </div>
        <div class="comp-footer">
          <button>Preview Block</button>
          <button>Copy to Clipboard</button>
        </div>
      </div>
    </div>
    """
    return HttpResponse(_ui2_page("Component Library", "Standardized form blocks", "build", content))


# ============================================================
# ENTERPRISE FEATURE 2: SMART DATA CLEANING QUEUE
# ============================================================
@login_required
@require_GET
def person_data_quality_ui(request):
    from django.http import HttpResponse, HttpResponseForbidden
    if not _can_view_registry(request.user):
        return HttpResponseForbidden("Permission denied")

    content = """
    <style>
      .queue-container { display: flex; gap: 24px; margin-top: 20px; align-items: flex-start; }
      .queue-sidebar { width: 300px; background: var(--glass-bg); border-radius: 12px; border: 1px solid var(--kobo-line); padding: 16px; }
      .queue-main { flex: 1; }
      
      .flag-item { padding: 12px; border-bottom: 1px solid var(--kobo-line); cursor: pointer; transition: background 0.2s; }
      .flag-item:hover { background: rgba(0, 166, 166, 0.05); }
      .flag-item.active { background: rgba(0, 166, 166, 0.1); border-left: 3px solid var(--kobo-teal); }
      .flag-item h4 { margin: 0 0 4px 0; font-size: 14px; color: var(--kobo-ink); }
      .flag-item p { margin: 0; font-size: 12px; color: #ff5e5e; font-weight: bold; }
      
      .review-card { background: var(--glass-bg-strong); border: 1px solid var(--kobo-line); border-radius: 16px; padding: 24px; box-shadow: var(--glass-shadow); }
      .review-card h2 { margin-top: 0; color: var(--kobo-ink); border-bottom: 1px solid var(--kobo-line); padding-bottom: 16px; margin-bottom: 24px; }
      
      .data-grid { display: grid; grid-template-columns: 150px 1fr; gap: 12px; margin-bottom: 24px; font-size: 14px; }
      .data-grid .label { color: var(--kobo-muted); font-weight: bold; }
      .data-grid .value { color: var(--kobo-ink); }
      .data-grid .value.highlight { color: #ff5e5e; font-weight: bold; background: rgba(255, 94, 94, 0.1); padding: 4px 8px; border-radius: 4px; display: inline-block; }
      
      .action-buttons { display: flex; gap: 16px; margin-top: 32px; border-top: 1px solid var(--kobo-line); padding-top: 24px; }
      .btn-approve { flex: 1; background: #22c55e; color: white; padding: 14px; border-radius: 8px; border: none; font-size: 16px; font-weight: bold; cursor: pointer; transition: transform 0.1s; }
      .btn-reject { flex: 1; background: #ef4444; color: white; padding: 14px; border-radius: 8px; border: none; font-size: 16px; font-weight: bold; cursor: pointer; transition: transform 0.1s; }
      .btn-approve:active, .btn-reject:active { transform: scale(0.98); }
    </style>

    <section class="hero">
      <h2>Data Cleaning Queue</h2>
      <p>AI-assisted anomaly detection. Review flagged submissions before they enter the final dataset.</p>
    </section>

    <div class="queue-container">
      <div class="queue-sidebar">
        <h3 style="margin-top:0; color:var(--kobo-ink); font-size:14px; border-bottom:1px solid var(--kobo-line); padding-bottom:12px;">3 Pending Reviews</h3>
        
        <div class="flag-item active">
          <h4>Submission #88492</h4>
          <p>⚠️ GPS Out of Bounds</p>
        </div>
        <div class="flag-item">
          <h4>Submission #88481</h4>
          <p>⚠️ Suspected Duplicate Name</p>
        </div>
        <div class="flag-item">
          <h4>Submission #88402</h4>
          <p>⚠️ Survey completed in 12s</p>
        </div>
      </div>
      
      <div class="queue-main">
        <div class="review-card">
          <h2>Submission #88492 Review</h2>
          
          <div class="data-grid">
            <div class="label">Project</div>
            <div class="value">Malaria Follow-up 2026</div>
            
            <div class="label">Submitted By</div>
            <div class="value">enumerator_04 (Jane Doe)</div>
            
            <div class="label">Time</div>
            <div class="value">Oct 12, 2026 14:32 PM</div>
            
            <div class="label">Patient Name</div>
            <div class="value">John Smith</div>
            
            <div class="label">GPS Coordinates</div>
            <div class="value highlight">40.7128° N, 74.0060° W (New York)</div>
            
            <div class="label">Anomaly Detail</div>
            <div class="value" style="color:var(--kobo-muted);">
              Expected location: <b>Nairobi, Kenya</b> based on project settings.<br>
              Distance from expected: <b>11,800 km</b>.
            </div>
          </div>
          
          <div class="action-buttons">
            <button class="btn-reject" onclick="alert('Submission Rejected. Moving to quarantine.')">Reject & Quarantine</button>
            <button class="btn-approve" onclick="alert('Submission Approved. Warning dismissed.')">Approve (Ignore Warning)</button>
          </div>
        </div>
      </div>
    </div>
    """
    return HttpResponse(_ui2_page("Data Quality", "Anomaly Detection Queue", "people", content))


# ============================================================
# ENTERPRISE FEATURE 3: VISUAL WEBHOOK BUILDER (Zapier-Lite)
# ============================================================
@login_required
@require_GET
def person_registry_automation_hub_ui(request):
    from django.http import HttpResponse, HttpResponseForbidden
    if not _can_view_registry(request.user):
        return HttpResponseForbidden("Permission denied")

    content = """
    <style>
      .automation-canvas { background: var(--kobo-bg); border: 1px solid var(--kobo-line); border-radius: 12px; padding: 40px; margin-top: 20px; position: relative; overflow: hidden; }
      
      /* Grid Background */
      .automation-canvas::before {
        content: ''; position: absolute; top: 0; left: 0; right: 0; bottom: 0;
        background-image: radial-gradient(var(--kobo-line) 1px, transparent 1px);
        background-size: 20px 20px; opacity: 0.5; z-index: 0;
      }
      
      .node { position: relative; z-index: 1; background: var(--glass-bg-strong); border: 1px solid var(--kobo-line); border-radius: 8px; padding: 16px; width: 350px; margin: 0 auto 40px auto; box-shadow: 0 4px 12px rgba(0,0,0,0.2); }
      .node-header { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; font-weight: bold; color: var(--kobo-ink); }
      .node-icon { width: 32px; height: 32px; border-radius: 8px; display: grid; place-items: center; color: white; font-size: 14px; }
      .trigger-icon { background: #3b82f6; }
      .condition-icon { background: #f59e0b; }
      .action-icon { background: #22c55e; }
      
      .node select, .node input { width: 100%; padding: 8px; border-radius: 6px; border: 1px solid var(--kobo-line); background: var(--kobo-panel); color: var(--kobo-ink); margin-bottom: 8px; box-sizing: border-box; }
      
      .connector { position: absolute; left: 50%; bottom: -40px; width: 2px; height: 40px; background: var(--kobo-line); transform: translateX(-50%); z-index: 0; }
      .connector::after { content: '↓'; position: absolute; bottom: -8px; left: -4px; color: var(--kobo-line); font-size: 16px; }
      
      .floating-toolbar { position: absolute; top: 20px; right: 20px; z-index: 2; display: flex; gap: 8px; }
      .floating-toolbar button { padding: 8px 16px; border-radius: 6px; border: none; cursor: pointer; font-weight: bold; }
      .btn-save { background: linear-gradient(135deg, var(--kobo-teal), var(--kobo-indigo)); color: white; }
    </style>

    <section class="hero">
      <h2>Visual Webhook Builder</h2>
      <p>Create automated IF/THEN workflows that trigger instantly when new Kobo submissions arrive.</p>
    </section>

    <div class="automation-canvas">
      <div class="floating-toolbar">
        <button class="btn ghost" style="background:var(--kobo-panel); color:var(--kobo-ink);">Test Run</button>
        <button class="btn-save" onclick="alert('Workflow Saved & Activated!')">Save Workflow</button>
      </div>

      <div class="node">
        <div class="node-header">
          <div class="node-icon trigger-icon">⚡</div>
          WHEN a new submission arrives
        </div>
        <select>
          <option>Project: Malaria Follow-up 2026</option>
          <option>Project: Water Quality Survey</option>
          <option>Any Project</option>
        </select>
        <div class="connector"></div>
      </div>

      <div class="node">
        <div class="node-header">
          <div class="node-icon condition-icon">❓</div>
          IF condition matches
        </div>
        <div style="display:flex; gap:8px;">
          <select style="flex:2;"><option>patient_status</option></select>
          <select style="flex:1;"><option>equals</option></select>
          <input type="text" style="flex:2;" value="CRITICAL">
        </div>
        <div class="connector"></div>
      </div>

      <div class="node" style="margin-bottom:0;">
        <div class="node-header">
          <div class="node-icon action-icon">✉️</div>
          THEN perform action
        </div>
        <select>
          <option>Send Email</option>
          <option>Send SMS (Twilio)</option>
          <option>POST to Custom Webhook</option>
        </select>
        <input type="text" placeholder="Recipient (e.g. manager@ngo.org)" value="manager@ngo.org">
        <input type="text" placeholder="Message template..." value="CRITICAL PATIENT LOGGED: {{full_name}}">
      </div>
    </div>
    """
    return HttpResponse(_ui2_page("Automation Hub", "Visual Workflows", "workflow", content))


# ============================================================
# ENTERPRISE FEATURE 4: AUTOMATED WEEKLY PDF REPORTS
# ============================================================
@login_required
@require_GET
def person_registry_reports_ui(request):
    from django.http import HttpResponse, HttpResponseForbidden
    if not _can_view_registry(request.user):
        return HttpResponseForbidden("Permission denied")

    content = """
    <style>
      .report-config { background: var(--glass-bg); border: 1px solid var(--kobo-line); border-radius: 16px; padding: 30px; margin-top: 20px; }
      .config-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 30px; }
      
      .form-group { margin-bottom: 20px; }
      .form-group label { display: block; color: var(--kobo-ink); font-weight: bold; margin-bottom: 8px; font-size: 14px; }
      .form-group input, .form-group select { width: 100%; padding: 12px; border-radius: 8px; border: 1px solid var(--kobo-line); background: var(--kobo-panel); color: var(--kobo-ink); box-sizing: border-box; }
      
      .schedule-box { border: 1px solid var(--kobo-teal); background: rgba(0, 166, 166, 0.05); padding: 16px; border-radius: 8px; display: flex; gap: 12px; align-items: center; margin-top: 10px; }
      .schedule-box .icon { font-size: 24px; }
      
      .preview-pane { border: 1px solid var(--kobo-line); border-radius: 8px; height: 100%; background: var(--kobo-bg); display: flex; flex-direction: column; }
      .preview-header { background: var(--kobo-panel-2); padding: 12px; border-bottom: 1px solid var(--kobo-line); font-weight: bold; color: var(--kobo-ink); text-align: center; border-radius: 8px 8px 0 0; }
      .preview-body { padding: 20px; flex: 1; display: grid; place-items: center; color: var(--kobo-muted); text-align: center; }
      
      .save-bar { margin-top: 30px; padding-top: 20px; border-top: 1px solid var(--kobo-line); display: flex; justify-content: flex-end; }
      .btn-save { padding: 12px 24px; border-radius: 8px; background: linear-gradient(135deg, var(--kobo-teal), var(--kobo-indigo)); color: white; border: none; font-weight: bold; font-size: 15px; cursor: pointer; }
    </style>

    <section class="hero">
      <h2>Automated Report Generator</h2>
      <p>Configure beautiful PDF data summaries that are automatically generated and emailed to stakeholders on a schedule.</p>
    </section>

    <div class="report-config">
      <div class="config-grid">
        
        <div>
          <div class="form-group">
            <label>Report Title</label>
            <input type="text" value="Weekly Field Operations Summary">
          </div>
          
          <div class="form-group">
            <label>Data Source (Project)</label>
            <select>
              <option>All Operations Forms</option>
              <option>Malaria Follow-up 2026</option>
            </select>
          </div>
          
          <div class="form-group">
            <label>Delivery Schedule</label>
            <select>
              <option>Every Friday at 5:00 PM</option>
              <option>Every Monday at 8:00 AM</option>
              <option>First of the Month</option>
            </select>
            <div class="schedule-box">
              <div class="icon">⏱️</div>
              <div>
                <strong>Cron Trigger Active</strong><br>
                <span style="font-size:12px; color:var(--kobo-muted);">Next run: Friday, Oct 16th, 5:00 PM</span>
              </div>
            </div>
          </div>
          
          <div class="form-group">
            <label>Email Recipients (Comma separated)</label>
            <input type="text" value="director@ngo.org, regional_manager@ngo.org">
          </div>
        </div>
        
        <div class="preview-pane">
          <div class="preview-header">PDF Template Preview</div>
          <div class="preview-body">
            <div>
              <div style="font-size:40px; margin-bottom:10px;">📄</div>
              <b>Executive Summary Template</b><br>
              <span style="font-size:12px;">Includes: Bar charts, Geographic heatmaps, Submission counts, and Data quality scores.</span>
              <br><br>
              <button class="btn ghost" style="background:var(--kobo-panel); color:var(--kobo-ink);">Change Template</button>
            </div>
          </div>
        </div>
        
      </div>
      
      <div class="save-bar">
        <button class="btn-save" onclick="alert('Report Schedule Saved! The PDF generator cron job has been updated.')">Save & Activate Schedule</button>
      </div>
    </div>
    """
    return HttpResponse(_ui2_page("Automated Reports", "PDF Generation", "analysis", content))


# ============================================================
# ENTERPRISE FEATURE 5: BULK PERMISSIONS MATRIX
# ============================================================
@login_required
@require_GET
def person_registry_enterprise_permissions_ui(request):
    from django.http import HttpResponse, HttpResponseForbidden
    if not _can_view_registry(request.user):
        return HttpResponseForbidden("Permission denied")

    content = """
    <style>
      .matrix-container { overflow-x: auto; background: var(--glass-bg); border-radius: 12px; border: 1px solid var(--kobo-line); margin-top: 20px; }
      .matrix-table { width: 100%; border-collapse: collapse; min-width: 800px; }
      .matrix-table th, .matrix-table td { padding: 12px 16px; border: 1px solid var(--kobo-line); text-align: center; }
      .matrix-table th { background: var(--kobo-panel-2); color: var(--kobo-ink); font-weight: bold; position: sticky; top: 0; }
      .matrix-table th:first-child, .matrix-table td:first-child { text-align: left; position: sticky; left: 0; background: var(--kobo-panel-2); width: 250px; font-weight: bold; color: var(--kobo-ink); }
      .matrix-table td { background: transparent; color: var(--kobo-muted); }
      
      /* Fancy Checkboxes */
      .matrix-table input[type="checkbox"] { width: 18px; height: 18px; accent-color: var(--kobo-teal); cursor: pointer; }
      
      .toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; margin-top:20px; }
      .btn-save { padding: 10px 20px; border-radius: 8px; background: linear-gradient(135deg, var(--kobo-teal), var(--kobo-indigo)); color: white; border: none; font-weight: bold; cursor: pointer; }
    </style>

    <section class="hero">
      <h2>Bulk Permissions Matrix</h2>
      <p>Instantly manage view, add, and edit rights across all your Kobo projects and users in one unified grid.</p>
    </section>
    
    <div class="toolbar">
      <div>
        <select style="padding:10px; border-radius:8px; border:1px solid var(--kobo-line); background:var(--glass-bg); color:var(--kobo-ink);">
          <option>Filter by Role: All Staff</option>
          <option>Filter by Role: Field Enumerators</option>
          <option>Filter by Role: Data Analysts</option>
        </select>
      </div>
      <button class="btn-save" onclick="alert('Permissions successfully synchronized across all Kobo assets.')">Synchronize Permissions</button>
    </div>

    <div class="matrix-container">
      <table class="matrix-table">
        <thead>
          <tr>
            <th>User / Team Member</th>
            <th>Project: Malaria 2026<br><small>Add / View / Edit</small></th>
            <th>Project: Water Quality<br><small>Add / View / Edit</small></th>
            <th>Project: Logistics<br><small>Add / View / Edit</small></th>
            <th>Project: HR Surveys<br><small>Add / View / Edit</small></th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>john.smith (Data Analyst)</td>
            <td><input type="checkbox"> &nbsp; <input type="checkbox" checked> &nbsp; <input type="checkbox"></td>
            <td><input type="checkbox"> &nbsp; <input type="checkbox" checked> &nbsp; <input type="checkbox"></td>
            <td><input type="checkbox"> &nbsp; <input type="checkbox" checked> &nbsp; <input type="checkbox"></td>
            <td><input type="checkbox"> &nbsp; <input type="checkbox"> &nbsp; <input type="checkbox"></td>
          </tr>
          <tr>
            <td>jane.doe (Enumerator)</td>
            <td><input type="checkbox" checked> &nbsp; <input type="checkbox"> &nbsp; <input type="checkbox"></td>
            <td><input type="checkbox" checked> &nbsp; <input type="checkbox"> &nbsp; <input type="checkbox"></td>
            <td><input type="checkbox"> &nbsp; <input type="checkbox"> &nbsp; <input type="checkbox"></td>
            <td><input type="checkbox"> &nbsp; <input type="checkbox"> &nbsp; <input type="checkbox"></td>
          </tr>
          <tr>
            <td>admin.team (Supervisors)</td>
            <td><input type="checkbox" checked> &nbsp; <input type="checkbox" checked> &nbsp; <input type="checkbox" checked></td>
            <td><input type="checkbox" checked> &nbsp; <input type="checkbox" checked> &nbsp; <input type="checkbox" checked></td>
            <td><input type="checkbox" checked> &nbsp; <input type="checkbox" checked> &nbsp; <input type="checkbox" checked></td>
            <td><input type="checkbox" checked> &nbsp; <input type="checkbox" checked> &nbsp; <input type="checkbox" checked></td>
          </tr>
        </tbody>
      </table>
    </div>
    """
    return HttpResponse(_ui2_page("Permissions Matrix", "Bulk Organization Access", "system", content))
