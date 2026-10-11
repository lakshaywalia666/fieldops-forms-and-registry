
from django.core.management.base import BaseCommand

from kpi.models.asset import Asset
from kobo.apps.openrosa.apps.logger.models import XForm
from kobo.apps.person_registry.models import FormFieldMapping


SKIP_NAME_PREFIXES = (
    "Auto ",
    "Universal ",
)

SKIP_UID_PREFIXES = (
    "DEMO_FORM_",
)

ALIASES = {
    "person_code": ["person_code", "person_uid", "person_id", "patient_code", "beneficiary_code"],
    "full_name": ["full_name", "name", "person_name", "patient_name", "beneficiary_name"],
    "phone": ["phone", "phone_number", "mobile", "mobile_number", "contact"],
    "age": ["age", "person_age", "patient_age"],
    "date_of_birth": ["date_of_birth", "dob", "birth_date"],
    "village": ["village", "address_village", "location_village"],
}


def skip_asset(asset):
    name = asset.name or ""
    uid = asset.uid or ""

    if any(name.startswith(prefix) for prefix in SKIP_NAME_PREFIXES):
        return True

    if any(uid.startswith(prefix) for prefix in SKIP_UID_PREFIXES):
        return True

    return False


def walk_survey_rows(content):
    rows = []

    def walk(obj):
        if isinstance(obj, dict):
            if "type" in obj and "name" in obj:
                rows.append(obj)
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for value in obj:
                walk(value)

    walk(content or {})
    return rows


def detect_fields(asset):
    rows = walk_survey_rows(asset.content)
    names = [str(r.get("name", "")).strip() for r in rows if r.get("name")]
    names_lower = {n.lower(): n for n in names}

    detected = {
        "person_code": "",
        "full_name": "",
        "phone": "",
        "age": "",
        "date_of_birth": "",
        "village": "",
    }

    for key, aliases in ALIASES.items():
        for alias in aliases:
            if alias.lower() in names_lower:
                detected[key] = names_lower[alias.lower()]
                break

    has_person_identity_group = any(n.lower() == "person_identity" for n in names)
    has_person_link_key = any(n.lower() == "person_link_key" for n in names)
    has_core_identity = bool(detected["person_code"] or detected["full_name"] or detected["phone"])

    is_person_linked = has_person_identity_group or has_person_link_key or has_core_identity
    return is_person_linked, detected


def latest_deployed_assets_by_name():
    latest = {}

    for asset in Asset.objects.filter(asset_type="survey").order_by("-date_created"):
        if skip_asset(asset):
            continue

        if asset.name in latest:
            continue

        xform = XForm.objects.filter(id_string=asset.uid).first()
        if not xform:
            continue

        latest[asset.name] = asset

    return latest


class Command(BaseCommand):
    help = "Production-register latest person-linked forms only"

    def handle(self, *args, **options):
        latest_assets = latest_deployed_assets_by_name()

        scanned = 0
        registered = 0
        skipped = 0
        active_uids = set()

        for name, asset in latest_assets.items():
            scanned += 1

            is_person_linked, detected = detect_fields(asset)

            if not is_person_linked:
                skipped += 1
                continue

            mapping, created = FormFieldMapping.objects.update_or_create(
                asset_uid=asset.uid,
                defaults={
                    "name_field": detected["full_name"] or "full_name",
                    "phone_field": detected["phone"] or "phone",
                    "age_field": detected["age"] or "age",
                    "dob_field": detected["date_of_birth"] or "date_of_birth",
                    "village_field": detected["village"] or "village",
                    "auto_create_person": True,
                },
            )

            active_uids.add(asset.uid)
            registered += 1
            status = "CREATED" if created else "UPDATED"

            self.stdout.write(
                f"{status}: {asset.name} uid={asset.uid} "
                f"name={mapping.name_field} phone={mapping.phone_field} "
                f"dob={mapping.dob_field} village={mapping.village_field}"
            )

        deleted_count = 0
        if active_uids:
            deleted_count, _ = FormFieldMapping.objects.exclude(asset_uid__in=active_uids).delete()

        self.stdout.write("")
        self.stdout.write("PRODUCTION PERSON-LINKED FORM REGISTRY COMPLETE")
        self.stdout.write(f"Latest deployed survey names scanned: {scanned}")
        self.stdout.write(f"Registered active forms: {registered}")
        self.stdout.write(f"Skipped non-person forms: {skipped}")
        self.stdout.write(f"Removed stale mappings: {deleted_count}")
