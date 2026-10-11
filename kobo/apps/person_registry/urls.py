from django.urls import path

from kobo.apps.person_registry import views

app_name = "person_registry"

urlpatterns = [
    path("analytics-live.json/", views.person_registry_bi_analytics_live_json, name="person-registry-analytics-live-json"),
    path("exports/", views.person_registry_exports_ui, name="person-registry-exports"),
    path("kpi-tracking/", views.person_registry_kpi_tracking_ui, name="person-registry-kpi-tracking"),
    path("geospatial-map/", views.person_registry_geospatial_map_ui, name="person-registry-geospatial-map"),
    path("custom-alerts/", views.person_registry_custom_alerts_ui, name="person-registry-custom-alerts"),
    path("system-health/", views.person_registry_system_health_dashboard_ui, name="person-registry-system-health"),
    path("form-map/", views.person_registry_form_map_ui, name="person-registry-form-map"),
    path("form-graph/", views.person_registry_form_graph_ui, name="person-registry-form-graph"),

    path("enterprise/", views.person_registry_enterprise_hub_ui, name="person-registry-enterprise-hub"),
    path("enterprise/orgs/", views.person_registry_enterprise_orgs_ui, name="person-registry-enterprise-orgs"),
    path("enterprise/permissions/", views.person_registry_enterprise_permissions_ui, name="person-registry-enterprise-permissions"),
    path("enterprise/notifications/", views.person_registry_enterprise_notifications_ui, name="person-registry-enterprise-notifications"),
    path("enterprise/notifications.json/", views.person_registry_enterprise_notifications_api, name="person-registry-enterprise-notifications-api"),
    path("enterprise/bulk-actions/", views.person_registry_enterprise_bulk_actions_ui, name="person-registry-enterprise-bulk-actions"),
    path("enterprise/privacy/", views.person_registry_enterprise_privacy_ui, name="person-registry-enterprise-privacy"),
    path("enterprise/health/", views.person_registry_enterprise_health_ui, name="person-registry-enterprise-health"),
    path("enterprise/test-center/", views.person_registry_enterprise_test_center_ui, name="person-registry-enterprise-test-center"),
    path("team-management/", views.person_registry_team_management_ui, name="person-registry-team-management"),
    path("black-hole/", views.person_registry_black_hole_ui, name="person-registry-black-hole"),

    path("my-work/", views.person_registry_my_work_ui, name="person-registry-my-work"),
    path("review-inbox/", views.person_registry_review_inbox_ui, name="person-registry-review-inbox"),
    path("duplicates/", views.person_registry_duplicates_ui, name="person-registry-duplicates"),
    path("tasks/", views.person_registry_tasks_ui, name="person-registry-tasks"),
    path("audit-log/", views.person_registry_audit_log_ui, name="person-registry-audit-log"),
    path("reports/", views.person_registry_reports_ui, name="person-registry-reports"),
    path("backup-restore/", views.person_registry_backup_restore_ui, name="person-registry-backup-restore"),
    path("assistant/", views.person_registry_chat_builder_ui, name="person-registry-assistant"),
    path("people/<str:person_code>/case-file/", views.person_registry_case_file_ui, name="person-registry-case-file"),

    path("universal-search.json/", views.person_registry_universal_search_api, name="person-registry-universal-search"),
    path("command-center/", views.person_registry_beautiful_command_center_ui, name="person-registry-command-center"),
    path("interlinking-tree/", views.person_registry_interlinking_tree_ui, name="person-registry-interlinking-tree"),

    path("smart-forms/", views.person_registry_smart_forms_manager_ui, name="person-registry-smart-forms-manager"),

    path("smart-form-designer/", views.person_registry_smart_form_designer_ui, name="person-registry-smart-form-designer"),


    path("future-forms/", views.person_registry_future_forms_ui, name="person-registry-future-forms"),

    path("autofill-admin/", views.person_registry_autofill_admin_ui, name="person-registry-autofill-admin"),

    path("automation/", views.person_registry_automation_hub_ui, name="person-registry-automation-hub"),

    path("advanced/", views.person_registry_advanced_ui, name="person-registry-advanced"),
    path("people/create/", views.person_create_dashboard_ui, name="person-create-dashboard"),
    path("data-quality/", views.person_data_quality_ui, name="person-data-quality"),
    path("sync-now/", views.person_registry_sync_now_ui, name="person-sync-now"),
    path("export/people.csv", views.person_registry_people_csv, name="person-people-csv"),
    path("system-status/", views.person_registry_system_status_ui, name="person-system-status"),
    path("api/summary.json", views.person_registry_summary_json, name="person-summary-json"),

    path("control-panel/", views.person_registry_control_panel_ui, name="person-registry-control-panel"),
    path("form-admin/", views.form_admin_dashboard_ui, name="form-admin-dashboard"),
    path("people/<str:person_code>/edit/", views.person_edit_dashboard_ui, name="person-edit-dashboard"),

    path("start/", views.person_registry_start_ui, name="person-registry-start"),
    path("analytics/", views.person_registry_bi_analytics_ui, name="person-analytics"),
    path("form-versions/", views.person_form_versions_ui, name="person-form-versions"),


    path("people/<str:person_code>/quick-fill/", views.person_quick_fill_ui, name="person-quick-fill"),


    path("fill-for-person/", views.fill_for_person_ui, name="fill-for-person"),

    path("carry-forward/", views.person_carry_forward_ui, name="person-carry-forward"),

    path("people/<str:person_code>/carry-forward.json/", views.person_carry_forward_api, name="person-carry-forward-api"),

    path("kobo-control/", views.kobo_control_center_ui, name="kobo-control-center"),

    path("lookup-people.csv", views.people_lookup_csv, name="people-lookup-csv"),

    path("lookup-person/", views.lookup_person_api, name="lookup-person-api"),

    path("worker-home/", views.worker_home_ui, name="worker-home"),

    path("home/", views.people_registry_home_redirect, name="people-registry-home"),

    path("logout/", views.people_registry_logout_ui, name="people-registry-logout"),

    path("login/", views.people_registry_login_ui, name="people-registry-login"),

    path("operations/", views.operations_ui, name="operations"),

    path("exports/deidentified.csv", views.deidentified_export_csv, name="deidentified-export"),

    path("exports/person-timelines.csv", views.person_timeline_export_csv, name="person-timeline-export"),

    path("export-center/", views.export_center_ui, name="export-center"),

    path("workers/", views.worker_dashboard_ui, name="workers"),


    path("exports/people.csv", views.people_export_csv, name="people-export-csv"),

    path("followups/", views.followups_ui, name="followups"),

    path("knowledge-search/", views.knowledge_search_ui, name="knowledge-search"),

    path("base-form-templates/", views.base_form_templates_ui, name="base-form-templates"),

    path("people/<str:person_code>/knowledge/", views.person_knowledge_api, name="person-knowledge"),

    path("people/<str:person_code>/profile/", views.person_profile_final_ui, name="person-profile"),

    path("person-search/", views.person_search_ui, name="person-search"),
    path("people-portfolio/", views.people_portfolio_ui, name="people-portfolio"),

    path("schema-builder/", views.schema_builder_ui, name="schema-builder"),

    path("dashboard/", views.person_registry_beautiful_command_center_ui, name="command-center"),

    path("file/create-custom-form/", views.file_create_custom_form_api, name="file-create-custom-form"),

    path("file/bucket-preview/", views.file_bucket_preview_api, name="file-bucket-preview"),

    path("file/create-form/", views.file_create_form_api, name="file-create-form"),

    path("file/preview-form/", views.file_preview_form_api, name="file-preview-form"),

    path("file-form-maker/", views.file_form_maker_ui, name="file-form-maker"),

    path("ai/create-form/", views.ai_create_form_api, name="ai-create-form"),

    path("ai/preview-form/", views.ai_preview_form_api, name="ai-preview-form"),

    path("ai-form-maker/", views.ai_form_maker_ui, name="ai-form-maker"),

    path("admin/assign-role/", views.admin_assign_role_api, name="admin-assign-role"),

    path("admin/create-user/", views.admin_create_user_api, name="admin-create-user"),

    path("admin/create-role/", views.admin_create_role_api, name="admin-create-role"),

    path("admin/create-person/", views.admin_create_person_api, name="admin-create-person"),

    path("admin/data/", views.admin_data_api, name="admin-data"),

    path("admin-panel/", views.admin_panel_ui, name="admin-panel"),

    path("merge-people/", views.merge_people_api, name="merge-people"),
    path("duplicates/", views.duplicate_candidates_api, name="duplicate-candidates"),
    path("create-linked-form/", views.create_linked_form_api, name="create-linked-form"),
    path("ui/", views.registry_ui, name="registry-ui"),
    path("link-existing-form/", views.link_existing_form_api, name="link-existing-form"),
    path("people/", views.people_list, name="people-list"),
    path("linked-submissions/<str:asset_uid>/<str:submission_id>/", views.linked_submission_detail_ui, name="linked-submission-detail"),
    path("people/<str:person_code>/timeline/", views.person_timeline, name="person-timeline"),
]

urlpatterns += [
    path("forms/<str:asset_uid>/fill/", views.person_registry_form_fill_redirect, name="form-fill-redirect"),
]

