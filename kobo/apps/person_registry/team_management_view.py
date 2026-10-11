from html import escape


ROLE_LABELS = {
    "super_admin": "Admin",
    "manager": "Team Manager",
    "reviewer": "Data Reviewer",
    "field_worker": "Field Worker",
    "viewer": "Viewer",
    "auditor": "Auditor",
}

ROLE_DESCRIPTIONS = {
    "super_admin": "Full command center control",
    "manager": "Manage team work and review progress",
    "reviewer": "Review submissions and quality issues",
    "field_worker": "Collect and update field data",
    "viewer": "Read-only monitoring access",
    "auditor": "Audit logs, exports, and compliance view",
}


def _team_code(value):
    cleaned = "".join(ch for ch in str(value or "").upper().strip() if ch.isalnum() or ch in "-_")
    return cleaned[:80]


def _org_path(org):
    names = []
    current = org
    guard = 0
    while current is not None and guard < 12:
        names.append(str(current.name or current.code or "Unit"))
        current = getattr(current, "parent", None)
        guard += 1
    return " / ".join(reversed(names))


def _seed_default_teams(OrganizationUnit):
    defaults = [
        ("India Command Center", "INDIA-HQ", "organization", ""),
        ("North Zone Team", "NORTH-ZONE", "region", "INDIA-HQ"),
        ("South Zone Team", "SOUTH-ZONE", "region", "INDIA-HQ"),
        ("East Zone Team", "EAST-ZONE", "region", "INDIA-HQ"),
        ("West Zone Team", "WEST-ZONE", "region", "INDIA-HQ"),
        ("Field Operations", "FIELD-OPS", "team", "INDIA-HQ"),
        ("Delhi NCR Operations", "DELHI-NCR", "district", "NORTH-ZONE"),
        ("Mumbai Field Unit", "MUMBAI-FIELD", "district", "WEST-ZONE"),
        ("Bengaluru Field Unit", "BENGALURU-FIELD", "district", "SOUTH-ZONE"),
        ("Kolkata Field Unit", "KOLKATA-FIELD", "district", "EAST-ZONE"),
        ("Quality Review Desk", "QUALITY-DESK", "team", "INDIA-HQ"),
        ("Data Governance Desk", "DATA-GOV", "team", "INDIA-HQ"),
    ]
    created = 0
    for name, code, unit_type, parent_code in defaults:
        parent = OrganizationUnit.objects.filter(code=parent_code).first() if parent_code else None
        _obj, was_created = OrganizationUnit.objects.get_or_create(
            code=code,
            defaults={
                "name": name,
                "unit_type": unit_type,
                "parent": parent,
                "active": True,
            },
        )
        if was_created:
            created += 1
    return created


def build_team_management_view(can_view_registry, page_renderer):
    def person_registry_team_management_ui(request):
        from django.contrib.auth import get_user_model
        from django.http import HttpResponse, HttpResponseForbidden
        from django.middleware.csrf import get_token
        from kobo.apps.person_registry.models import OrganizationUnit, Person, UserOrgRole, FormOrgAssignment
        from kpi.models.asset import Asset

        if not request.user.is_authenticated or not can_view_registry(request.user):
            return HttpResponseForbidden("Permission denied")

        User = get_user_model()
        can_manage = bool(request.user.is_superuser or request.user.is_staff)
        message = ""

        if request.method == "POST":
            if not can_manage:
                return HttpResponseForbidden("Only admin users can manage teams")
            action = request.POST.get("action") or ""

            if action == "seed_default_teams":
                created = _seed_default_teams(OrganizationUnit)
                message = f"Demo team structure ready. New teams created: {created}."

            elif action == "create_team":
                name = (request.POST.get("name") or "").strip()
                code = _team_code(request.POST.get("code") or name)
                unit_type = request.POST.get("unit_type") or "team"
                parent_id = request.POST.get("parent_id") or ""
                parent = OrganizationUnit.objects.filter(id=parent_id).first() if parent_id else None
                if name and code:
                    obj, created = OrganizationUnit.objects.get_or_create(
                        code=code,
                        defaults={
                            "name": name,
                            "unit_type": unit_type,
                            "parent": parent,
                            "active": True,
                        },
                    )
                    if not created:
                        obj.name = name
                        obj.unit_type = unit_type
                        obj.parent = parent
                        obj.active = True
                        obj.save(update_fields=["name", "unit_type", "parent", "active"])
                    message = "Team created." if created else "Team updated."
                else:
                    message = "Team name and code are required."

            elif action == "assign_role":
                user = User.objects.filter(id=request.POST.get("user_id")).first()
                org = OrganizationUnit.objects.filter(id=request.POST.get("org_id")).first()
                role = request.POST.get("role") or "viewer"
                if user and org and role in ROLE_LABELS:
                    obj, created = UserOrgRole.objects.get_or_create(
                        user=user,
                        org_unit=org,
                        role=role,
                        defaults={"active": True},
                    )
                    if not obj.active:
                        obj.active = True
                        obj.save(update_fields=["active"])
                    message = f"{user.username} assigned as {ROLE_LABELS[role]} for {org.name}."
                else:
                    message = "Select a user, team, and role."

            elif action == "assign_form":
                org = OrganizationUnit.objects.filter(id=request.POST.get("org_id")).first()
                asset = Asset.objects.filter(uid=request.POST.get("asset_uid"), asset_type="survey").first()
                if org and asset:
                    FormOrgAssignment.objects.update_or_create(
                        org_unit=org,
                        asset_uid=asset.uid,
                        defaults={"form_name": asset.name or asset.uid},
                    )
                    message = f"{asset.name or asset.uid} assigned to {org.name}."
                else:
                    message = "Select a team and a deployed form."

            elif action == "deactivate_role":
                role_obj = UserOrgRole.objects.filter(id=request.POST.get("role_id")).first()
                if role_obj:
                    role_obj.active = False
                    role_obj.save(update_fields=["active"])
                    message = "Role assignment deactivated."

        csrf = get_token(request)
        orgs = list(OrganizationUnit.objects.select_related("parent").order_by("unit_type", "name")[:500])
        users = list(User.objects.order_by("username")[:500])
        roles = list(UserOrgRole.objects.select_related("user", "org_unit").order_by("-active", "org_unit__name", "user__username")[:800])
        assets = list(Asset.objects.filter(asset_type="survey").order_by("name")[:600])
        assignments = list(FormOrgAssignment.objects.select_related("org_unit").order_by("org_unit__name", "form_name")[:900])

        org_options = "".join(
            f'<option value="{org.id}">{escape(org.name)} ({escape(org.code)})</option>'
            for org in orgs
        )
        parent_options = '<option value="">No parent</option>' + org_options
        user_options = "".join(
            f'<option value="{user.id}">{escape(user.username)}{" - staff" if user.is_staff else ""}</option>'
            for user in users
        )
        role_options = "".join(
            f'<option value="{key}">{escape(label)}</option>'
            for key, label in ROLE_LABELS.items()
        )
        form_options = "".join(
            f'<option value="{escape(asset.uid)}">{escape(asset.name or asset.uid)} ({escape(asset.uid)})</option>'
            for asset in assets
        )

        active_role_count = UserOrgRole.objects.filter(active=True).count()
        manager_count = UserOrgRole.objects.filter(active=True, role="manager").count()
        reviewer_count = UserOrgRole.objects.filter(active=True, role="reviewer").count()
        worker_count = UserOrgRole.objects.filter(active=True, role="field_worker").count()
        assigned_form_count = FormOrgAssignment.objects.values("asset_uid").distinct().count()

        team_rows = "".join(
            f"""
            <tr>
              <td><b>{escape(org.name)}</b><br><span>{escape(org.code)}</span></td>
              <td>{escape(org.unit_type.title())}</td>
              <td>{escape(_org_path(org))}</td>
              <td>{org.user_roles.filter(active=True).count()}</td>
              <td>{org.people.count()}</td>
              <td>{org.form_assignments.count()}</td>
              <td><span class="team-pill {'ok' if org.active else 'off'}">{'Active' if org.active else 'Inactive'}</span></td>
            </tr>
            """
            for org in orgs
        ) or '<tr><td colspan="7">No teams yet. Use Seed Demo Teams or create your first team.</td></tr>'

        hierarchy_rows = ""
        for org in orgs:
            depth = max(0, len(_org_path(org).split(" / ")) - 1)
            hierarchy_rows += f"""
            <tr>
              <td><span style="padding-left:{min(depth * 18, 90)}px"><b>{escape(org.name)}</b></span><br><span style="padding-left:{min(depth * 18, 90)}px">{escape(org.code)}</span></td>
              <td>{escape(org.unit_type.title())}</td>
              <td>{escape(org.parent.name) if org.parent else "Root"}</td>
              <td>{org.user_roles.filter(active=True, role='manager').count()}</td>
              <td>{org.user_roles.filter(active=True, role='reviewer').count()}</td>
              <td>{org.user_roles.filter(active=True, role='field_worker').count()}</td>
            </tr>
            """
        if not hierarchy_rows:
            hierarchy_rows = '<tr><td colspan="6">No hierarchy available.</td></tr>'

        role_rows = ""
        for role in roles:
            label = ROLE_LABELS.get(role.role, role.role)
            desc = ROLE_DESCRIPTIONS.get(role.role, "")
            action = ""
            if can_manage and role.active:
                action = f"""
                <form method="post" class="inline-form">
                  <input type="hidden" name="csrfmiddlewaretoken" value="{csrf}">
                  <input type="hidden" name="action" value="deactivate_role">
                  <input type="hidden" name="role_id" value="{role.id}">
                  <button type="submit">Deactivate</button>
                </form>
                """
            role_rows += f"""
            <tr>
              <td><b>{escape(role.user.username)}</b><br><span>{escape(role.user.email or '')}</span></td>
              <td>{escape(role.org_unit.name)}</td>
              <td><span class="team-pill role">{escape(label)}</span><br><small>{escape(desc)}</small></td>
              <td><span class="team-pill {'ok' if role.active else 'off'}">{'Active' if role.active else 'Inactive'}</span></td>
              <td>{action}</td>
            </tr>
            """
        if not role_rows:
            role_rows = '<tr><td colspan="5">No role assignments yet.</td></tr>'

        form_rows = ""
        for item in assignments:
            form_rows += f"""
            <tr>
              <td><b>{escape(item.form_name or item.asset_uid)}</b><br><span>{escape(item.asset_uid)}</span></td>
              <td>{escape(item.org_unit.name)}</td>
              <td>{escape(_org_path(item.org_unit))}</td>
            </tr>
            """
        if not form_rows:
            form_rows = '<tr><td colspan="3">No forms assigned to organization units yet.</td></tr>'

        matrix_rows = ""
        for user in users:
            active_roles = list(user.person_registry_org_roles.filter(active=True).select_related("org_unit"))
            chips = "".join(
                f'<span class="team-pill role">{escape(ROLE_LABELS.get(item.role, item.role))}: {escape(item.org_unit.name)}</span>'
                for item in active_roles[:10]
            ) or '<span class="team-muted">No role assigned</span>'
            matrix_rows += f"""
            <tr>
              <td><b>{escape(user.username)}</b><br><span>{'Staff/Admin' if user.is_staff else 'Standard user'}</span></td>
              <td>{chips}</td>
              <td>{user.person_registry_org_roles.filter(active=True, role='super_admin').count()}</td>
              <td>{user.person_registry_org_roles.filter(active=True, role='manager').count()}</td>
              <td>{user.person_registry_org_roles.filter(active=True, role='field_worker').count()}</td>
            </tr>
            """

        content = f"""
        <style>
          .team-hero-grid {{ display:grid; grid-template-columns:minmax(0,1fr) minmax(260px,.42fr); gap:16px; align-items:end; }}
          .team-hero-note {{ background:#102a31; color:#e9fbfb; border-radius:14px; padding:16px; }}
          .team-hero-note b {{ display:block; color:#fff; font-size:28px; line-height:1; }}
          .team-hero-note span {{ display:block; color:#b9d8db; font-size:12px; margin-top:7px; }}
          .team-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin:14px 0; }}
          .team-kpi {{ background:#fff; border:1px solid #d8e5e5; border-radius:12px; padding:14px; box-shadow:0 6px 18px rgba(20,60,70,.05); }}
          .team-kpi b {{ display:block; font-size:27px; color:#122f34; line-height:1.05; letter-spacing:-.03em; }}
          .team-kpi span {{ display:block; color:#60777d; font-size:12px; margin-top:5px; font-weight:800; text-transform:uppercase; letter-spacing:.04em; }}
          .team-panel-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:12px; }}
          .team-card {{ background:#fff; border:1px solid #d8e5e5; border-radius:12px; padding:15px; margin-bottom:12px; box-shadow:0 6px 18px rgba(20,60,70,.05); }}
          .team-card h3 {{ margin:0 0 10px; color:#122f34; font-size:17px; }}
          .team-card label {{ display:block; color:#60777d; font-size:12px; font-weight:900; margin:8px 0 4px; }}
          .team-card input, .team-card select {{ width:100%; height:39px; border:1px solid #cddddd; border-radius:8px; padding:0 10px; }}
          .team-card button, .inline-form button {{ border:none; border-radius:8px; background:#008b8b; color:#fff; font-weight:900; padding:10px 12px; cursor:pointer; margin-top:10px; }}
          .inline-form {{ display:inline; }}
          .inline-form button {{ background:#64748b; padding:7px 10px; margin:0; }}
          .team-table-wrap {{ overflow:auto; border:1px solid #d8e5e5; border-radius:10px; background:#fff; }}
          .team-table {{ width:100%; border-collapse:collapse; min-width:760px; }}
          .team-table th, .team-table td {{ padding:10px 12px; border-bottom:1px solid #edf2f2; text-align:left; vertical-align:top; }}
          .team-table th {{ background:#f3fbfb; color:#122f34; }}
          .team-table span, .team-muted {{ color:#60777d; font-size:12px; }}
          .team-pill {{ display:inline-block; border-radius:999px; background:#eef7f7; color:#245f63; padding:3px 8px; font-size:11px; font-weight:800; margin:2px 4px 2px 0; }}
          .team-pill.ok {{ background:#dcfce7; color:#166534; }}
          .team-pill.off {{ background:#fee2e2; color:#991b1b; }}
          .team-pill.role {{ background:#e0f2fe; color:#075985; }}
          .team-alert {{ background:#ecfeff; color:#155e75; border:1px solid #a5f3fc; border-radius:8px; padding:10px 12px; margin:12px 0; }}
          .team-split {{ display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:12px; }}
          @media(max-width:980px) {{ .team-hero-grid,.team-split {{ grid-template-columns:1fr; }} }}
        </style>
        <section class="hero">
          <div class="team-hero-grid">
            <div>
              <h2>Organization And Team Management</h2>
              <p>Create a full organization hierarchy, assign managers and field teams, connect forms to units, and keep role coverage visible for a large operation.</p>
              <div class="actions" style="margin-top:12px">
                <a class="btn" href="/api/v2/person-registry/enterprise/">Enterprise Hub</a>
                <a class="btn" href="/api/v2/person-registry/enterprise/orgs/">Organization Units</a>
                <a class="btn ghost" href="/api/v2/person-registry/dashboard/">Command Center</a>
              </div>
            </div>
            <div class="team-hero-note">
              <b>{active_role_count}</b>
              <span>Active role assignments across all teams and organization units.</span>
            </div>
          </div>
        </section>
        {f'<div class="team-alert">{escape(message)}</div>' if message else ''}
        <section class="team-grid">
          <div class="team-kpi"><b>{OrganizationUnit.objects.count()}</b><span>Teams / org units</span></div>
          <div class="team-kpi"><b>{manager_count}</b><span>Team managers</span></div>
          <div class="team-kpi"><b>{reviewer_count}</b><span>Reviewers</span></div>
          <div class="team-kpi"><b>{worker_count}</b><span>Field workers</span></div>
          <div class="team-kpi"><b>{assigned_form_count}</b><span>Forms assigned</span></div>
          <div class="team-kpi"><b>{User.objects.count()}</b><span>System users</span></div>
          <div class="team-kpi"><b>{Person.objects.exclude(org_unit__isnull=True).count()}</b><span>People assigned to teams</span></div>
        </section>

        <section class="team-panel-grid">
          <div class="team-card">
            <h3>Create Team</h3>
            <form method="post">
              <input type="hidden" name="csrfmiddlewaretoken" value="{csrf}">
              <input type="hidden" name="action" value="create_team">
              <label>Team Name</label>
              <input name="name" placeholder="Example: Delhi Field Team" {'disabled' if not can_manage else ''}>
              <label>Team Code</label>
              <input name="code" placeholder="DELHI-FIELD" {'disabled' if not can_manage else ''}>
              <label>Type</label>
              <select name="unit_type" {'disabled' if not can_manage else ''}>
                <option value="team">Team</option>
                <option value="facility">Facility</option>
                <option value="district">District</option>
                <option value="region">Region</option>
                <option value="organization">Organization</option>
              </select>
              <label>Parent Team</label>
              <select name="parent_id" {'disabled' if not can_manage else ''}>{parent_options}</select>
              <button type="submit" {'disabled' if not can_manage else ''}>Save Team</button>
            </form>
          </div>
          <div class="team-card">
            <h3>Assign Role</h3>
            <form method="post">
              <input type="hidden" name="csrfmiddlewaretoken" value="{csrf}">
              <input type="hidden" name="action" value="assign_role">
              <label>User</label>
              <select name="user_id" {'disabled' if not can_manage else ''}>{user_options}</select>
              <label>Team</label>
              <select name="org_id" {'disabled' if not can_manage else ''}>{org_options}</select>
              <label>Role</label>
              <select name="role" {'disabled' if not can_manage else ''}>{role_options}</select>
              <button type="submit" {'disabled' if not can_manage else ''}>Assign Role</button>
            </form>
            <form method="post">
              <input type="hidden" name="csrfmiddlewaretoken" value="{csrf}">
              <input type="hidden" name="action" value="seed_default_teams">
              <button type="submit" {'disabled' if not can_manage else ''}>Seed Demo Teams</button>
            </form>
          </div>
          <div class="team-card">
            <h3>Assign Form To Unit</h3>
            <form method="post">
              <input type="hidden" name="csrfmiddlewaretoken" value="{csrf}">
              <input type="hidden" name="action" value="assign_form">
              <label>Organization Unit</label>
              <select name="org_id" {'disabled' if not can_manage else ''}>{org_options}</select>
              <label>Kobo Form</label>
              <select name="asset_uid" {'disabled' if not can_manage else ''}>{form_options}</select>
              <button type="submit" {'disabled' if not can_manage else ''}>Assign Form</button>
            </form>
          </div>
        </section>

        <section class="team-split">
          <div class="team-card">
            <h3>Organization Hierarchy</h3>
            <div class="team-table-wrap"><table class="team-table">
              <thead><tr><th>Unit</th><th>Type</th><th>Parent</th><th>Managers</th><th>Reviewers</th><th>Workers</th></tr></thead>
              <tbody>{hierarchy_rows}</tbody>
            </table></div>
          </div>

          <div class="team-card">
            <h3>Form Ownership</h3>
            <div class="team-table-wrap"><table class="team-table">
              <thead><tr><th>Form</th><th>Owner Unit</th><th>Hierarchy Path</th></tr></thead>
              <tbody>{form_rows}</tbody>
            </table></div>
          </div>
        </section>

        <section class="team-card">
          <h3>Teams And Units</h3>
          <div class="team-table-wrap"><table class="team-table">
            <thead><tr><th>Team</th><th>Type</th><th>Hierarchy Path</th><th>Roles</th><th>People</th><th>Forms</th><th>Status</th></tr></thead>
            <tbody>{team_rows}</tbody>
          </table></div>
        </section>

        <section class="team-card">
          <h3>User Role Matrix</h3>
          <div class="team-table-wrap"><table class="team-table">
            <thead><tr><th>User</th><th>Active Roles</th><th>Admin</th><th>Team Manager</th><th>Field Worker</th></tr></thead>
            <tbody>{matrix_rows}</tbody>
          </table></div>
        </section>

        <section class="team-card">
          <h3>Role Assignments</h3>
          <div class="team-table-wrap"><table class="team-table">
            <thead><tr><th>User</th><th>Team</th><th>Role</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>{role_rows}</tbody>
          </table></div>
        </section>
        """
        return HttpResponse(page_renderer("Team Management", "Large organization roles, units, and form ownership", "team", content))

    return person_registry_team_management_ui
