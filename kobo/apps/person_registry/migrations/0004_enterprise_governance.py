
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("person_registry", "0003_production_ops"),
    ]

    operations = [
        migrations.CreateModel(
            name="OrganizationUnit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=255)),
                ("code", models.CharField(max_length=80, unique=True)),
                ("unit_type", models.CharField(choices=[("organization", "Organization"), ("region", "Region"), ("district", "District"), ("facility", "Facility"), ("team", "Team")], default="team", max_length=40)),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("parent", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="children", to="person_registry.organizationunit")),
            ],
            options={"ordering": ["unit_type", "name"]},
        ),
        migrations.AddField(
            model_name="person",
            name="org_unit",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="people", to="person_registry.organizationunit"),
        ),
        migrations.CreateModel(
            name="UserOrgRole",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("role", models.CharField(choices=[("super_admin", "Super Admin"), ("manager", "Manager"), ("reviewer", "Data Reviewer"), ("field_worker", "Field Worker"), ("viewer", "Viewer"), ("auditor", "Auditor")], default="field_worker", max_length=40)),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("org_unit", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="user_roles", to="person_registry.organizationunit")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="person_registry_org_roles", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["org_unit__name", "role"], "unique_together": {("user", "org_unit", "role")}},
        ),
        migrations.CreateModel(
            name="FormOrgAssignment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("asset_uid", models.CharField(max_length=100)),
                ("form_name", models.CharField(blank=True, default="", max_length=255)),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("org_unit", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="form_assignments", to="person_registry.organizationunit")),
            ],
            options={"ordering": ["org_unit__name", "form_name"], "unique_together": {("org_unit", "asset_uid")}},
        ),
        migrations.CreateModel(
            name="Notification",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=255)),
                ("message", models.TextField(blank=True, default="")),
                ("level", models.CharField(default="info", max_length=40)),
                ("status", models.CharField(default="unread", max_length=40)),
                ("target_url", models.CharField(blank=True, default="", max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("read_at", models.DateTimeField(blank=True, null=True)),
                ("recipient", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="person_registry_notifications", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="BulkActionLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=100)),
                ("status", models.CharField(default="done", max_length=40)),
                ("selected_count", models.IntegerField(default=0)),
                ("message", models.TextField(blank=True, default="")),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="person_registry_bulk_actions", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="DataRetentionPolicy",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(default="Default policy", max_length=255)),
                ("archive_after_days", models.IntegerField(default=3650)),
                ("allow_export", models.BooleanField(default=True)),
                ("allow_delete", models.BooleanField(default=False)),
                ("hide_merged_people", models.BooleanField(default=True)),
                ("sensitive_fields", models.JSONField(blank=True, default=list)),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-active", "name"]},
        ),
        migrations.CreateModel(
            name="SystemTestRun",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(default="unknown", max_length=40)),
                ("summary", models.TextField(blank=True, default="")),
                ("results", models.JSONField(blank=True, default=list)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("run_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="person_registry_test_runs", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
