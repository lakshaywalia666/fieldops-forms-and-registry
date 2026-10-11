import hashlib
import re
import uuid

from django.conf import settings
from django.db import models


def clean_code_part(value, fallback="NA", max_len=8):
    value = str(value or "").strip().upper()
    value = re.sub(r"[^A-Z0-9]", "", value)
    if not value:
        value = fallback
    return value[:max_len]


class Person(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    person_code = models.CharField(max_length=128, unique=True)

    full_name = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    age = models.CharField(max_length=50, blank=True)
    date_of_birth = models.CharField(max_length=20, blank=True)
    village = models.CharField(max_length=255, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="person_registry_people",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.person_code} - {self.full_name}"



    is_merged = models.BooleanField(default=False)
    merged_into = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="merged_duplicates")
    merged_at = models.DateTimeField(null=True, blank=True)

    org_unit = models.ForeignKey("person_registry.OrganizationUnit", null=True, blank=True, on_delete=models.SET_NULL, related_name="people")

class FormFieldMapping(models.Model):
    asset_uid = models.CharField(max_length=255, unique=True)

    name_field = models.CharField(max_length=255, blank=True)
    phone_field = models.CharField(max_length=255, blank=True)
    age_field = models.CharField(max_length=255, blank=True)
    dob_field = models.CharField(max_length=255, blank=True)
    village_field = models.CharField(max_length=255, blank=True)

    auto_create_person = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.asset_uid


class LinkedSubmission(models.Model):
    person = models.ForeignKey(
        Person,
        on_delete=models.CASCADE,
        related_name="linked_submissions",
    )

    asset_uid = models.CharField(max_length=255)
    submission_id = models.CharField(max_length=255, blank=True)
    submission_uuid = models.CharField(max_length=255, blank=True)

    form_name = models.CharField(max_length=255, blank=True)
    link_status = models.CharField(max_length=50, default="linked")
    link_confidence = models.FloatField(default=1.0)
    link_reason = models.CharField(max_length=255, blank=True)

    linked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("asset_uid", "submission_id")

    def __str__(self):
        return f"{self.person.person_code} -> {self.asset_uid} #{self.submission_id}"


def generate_person_code(first_name="", date_of_birth="", village="", prefix="P"):
    first_word = str(first_name or "").strip().split(" ")[0] if str(first_name or "").strip() else ""
    first_part = clean_code_part(first_word, fallback="NONAME", max_len=4)

    dob_digits = re.sub(r"[^0-9]", "", str(date_of_birth or ""))
    if len(dob_digits) >= 8:
        dob_part = dob_digits[:8]
    else:
        dob_part = "NODOB"

    village_part = clean_code_part(village, fallback="NOVIL", max_len=6)

    raw = f"{first_word}|{date_of_birth}|{village}".lower()
    hash_part = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:4].upper()

    base_code = f"{prefix}-{first_part}-{dob_part}-{village_part}-{hash_part}"
    candidate = base_code
    counter = 2

    while Person.objects.filter(person_code=candidate).exists():
        candidate = f"{base_code}-{counter:02d}"
        counter += 1

    return candidate


# PRODUCTION OPS MODELS
from django.conf import settings as _ops_settings
from django.db import models as _ops_models


class AuditLog(_ops_models.Model):
    actor = _ops_models.ForeignKey(_ops_settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=_ops_models.SET_NULL, related_name="person_registry_audit_logs")
    action = _ops_models.CharField(max_length=100)
    target_type = _ops_models.CharField(max_length=100, blank=True, default="")
    target_id = _ops_models.CharField(max_length=200, blank=True, default="")
    message = _ops_models.TextField(blank=True, default="")
    metadata = _ops_models.JSONField(default=dict, blank=True)
    created_at = _ops_models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class DataReviewItem(_ops_models.Model):
    linked_submission = _ops_models.OneToOneField("person_registry.LinkedSubmission", null=True, blank=True, on_delete=_ops_models.CASCADE)
    person = _ops_models.ForeignKey("person_registry.Person", null=True, blank=True, on_delete=_ops_models.SET_NULL)
    asset_uid = _ops_models.CharField(max_length=100, blank=True, default="")
    form_name = _ops_models.CharField(max_length=255, blank=True, default="")
    submission_id = _ops_models.IntegerField(null=True, blank=True)
    status = _ops_models.CharField(max_length=40, default="pending")
    priority = _ops_models.CharField(max_length=40, default="normal")
    issue_type = _ops_models.CharField(max_length=100, blank=True, default="")
    message = _ops_models.TextField(blank=True, default="")
    assigned_to = _ops_models.ForeignKey(_ops_settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=_ops_models.SET_NULL, related_name="assigned_review_items")
    created_at = _ops_models.DateTimeField(auto_now_add=True)
    updated_at = _ops_models.DateTimeField(auto_now=True)
    reviewed_at = _ops_models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class WorkflowTask(_ops_models.Model):
    person = _ops_models.ForeignKey("person_registry.Person", null=True, blank=True, on_delete=_ops_models.CASCADE)
    title = _ops_models.CharField(max_length=255)
    description = _ops_models.TextField(blank=True, default="")
    status = _ops_models.CharField(max_length=40, default="open")
    due_date = _ops_models.DateField(null=True, blank=True)
    source_asset_uid = _ops_models.CharField(max_length=100, blank=True, default="")
    source_submission_id = _ops_models.IntegerField(null=True, blank=True)
    assigned_to = _ops_models.ForeignKey(_ops_settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=_ops_models.SET_NULL, related_name="assigned_workflow_tasks")
    created_at = _ops_models.DateTimeField(auto_now_add=True)
    updated_at = _ops_models.DateTimeField(auto_now=True)
    completed_at = _ops_models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["status", "due_date", "-created_at"]


class PersonNote(_ops_models.Model):
    person = _ops_models.ForeignKey("person_registry.Person", on_delete=_ops_models.CASCADE, related_name="notes")
    note = _ops_models.TextField()
    created_by = _ops_models.ForeignKey(_ops_settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=_ops_models.SET_NULL)
    created_at = _ops_models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class PersonMergeHistory(_ops_models.Model):
    master_person = _ops_models.ForeignKey("person_registry.Person", on_delete=_ops_models.CASCADE, related_name="merge_master_records")
    duplicate_person = _ops_models.ForeignKey("person_registry.Person", on_delete=_ops_models.CASCADE, related_name="merge_duplicate_records")
    performed_by = _ops_models.ForeignKey(_ops_settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=_ops_models.SET_NULL)
    reason = _ops_models.TextField(blank=True, default="")
    created_at = _ops_models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


# ENTERPRISE GOVERNANCE MODELS
from django.conf import settings as _eg_settings
from django.db import models as _eg_models


class OrganizationUnit(_eg_models.Model):
    UNIT_TYPES = [
        ("organization", "Organization"),
        ("region", "Region"),
        ("district", "District"),
        ("facility", "Facility"),
        ("team", "Team"),
    ]

    name = _eg_models.CharField(max_length=255)
    code = _eg_models.CharField(max_length=80, unique=True)
    unit_type = _eg_models.CharField(max_length=40, choices=UNIT_TYPES, default="team")
    parent = _eg_models.ForeignKey("self", null=True, blank=True, on_delete=_eg_models.CASCADE, related_name="children")
    active = _eg_models.BooleanField(default=True)
    created_at = _eg_models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["unit_type", "name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class UserOrgRole(_eg_models.Model):
    ROLES = [
        ("super_admin", "Super Admin"),
        ("manager", "Manager"),
        ("reviewer", "Data Reviewer"),
        ("field_worker", "Field Worker"),
        ("viewer", "Viewer"),
        ("auditor", "Auditor"),
    ]

    user = _eg_models.ForeignKey(_eg_settings.AUTH_USER_MODEL, on_delete=_eg_models.CASCADE, related_name="person_registry_org_roles")
    org_unit = _eg_models.ForeignKey("person_registry.OrganizationUnit", on_delete=_eg_models.CASCADE, related_name="user_roles")
    role = _eg_models.CharField(max_length=40, choices=ROLES, default="field_worker")
    active = _eg_models.BooleanField(default=True)
    created_at = _eg_models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "org_unit", "role")]
        ordering = ["org_unit__name", "role"]


class FormOrgAssignment(_eg_models.Model):
    org_unit = _eg_models.ForeignKey("person_registry.OrganizationUnit", on_delete=_eg_models.CASCADE, related_name="form_assignments")
    asset_uid = _eg_models.CharField(max_length=100)
    form_name = _eg_models.CharField(max_length=255, blank=True, default="")
    active = _eg_models.BooleanField(default=True)
    created_at = _eg_models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("org_unit", "asset_uid")]
        ordering = ["org_unit__name", "form_name"]


class Notification(_eg_models.Model):
    recipient = _eg_models.ForeignKey(_eg_settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=_eg_models.CASCADE, related_name="person_registry_notifications")
    title = _eg_models.CharField(max_length=255)
    message = _eg_models.TextField(blank=True, default="")
    level = _eg_models.CharField(max_length=40, default="info")
    status = _eg_models.CharField(max_length=40, default="unread")
    target_url = _eg_models.CharField(max_length=500, blank=True, default="")
    created_at = _eg_models.DateTimeField(auto_now_add=True)
    read_at = _eg_models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class BulkActionLog(_eg_models.Model):
    actor = _eg_models.ForeignKey(_eg_settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=_eg_models.SET_NULL, related_name="person_registry_bulk_actions")
    action = _eg_models.CharField(max_length=100)
    status = _eg_models.CharField(max_length=40, default="done")
    selected_count = _eg_models.IntegerField(default=0)
    message = _eg_models.TextField(blank=True, default="")
    metadata = _eg_models.JSONField(default=dict, blank=True)
    created_at = _eg_models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class DataRetentionPolicy(_eg_models.Model):
    name = _eg_models.CharField(max_length=255, default="Default policy")
    archive_after_days = _eg_models.IntegerField(default=3650)
    allow_export = _eg_models.BooleanField(default=True)
    allow_delete = _eg_models.BooleanField(default=False)
    hide_merged_people = _eg_models.BooleanField(default=True)
    sensitive_fields = _eg_models.JSONField(default=list, blank=True)
    active = _eg_models.BooleanField(default=True)
    created_at = _eg_models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-active", "name"]


class SystemTestRun(_eg_models.Model):
    run_by = _eg_models.ForeignKey(_eg_settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=_eg_models.SET_NULL, related_name="person_registry_test_runs")
    status = _eg_models.CharField(max_length=40, default="unknown")
    summary = _eg_models.TextField(blank=True, default="")
    results = _eg_models.JSONField(default=list, blank=True)
    created_at = _eg_models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
