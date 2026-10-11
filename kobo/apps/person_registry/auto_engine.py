import json
import re
from django.db import transaction
from django.db.models import Q

from kobo.apps.openrosa.apps.logger.models import XForm
from kobo.apps.openrosa.apps.viewer.models.parsed_instance import ParsedInstance

from kobo.apps.person_registry.models import (
    Person,
    FormFieldMapping,
    LinkedSubmission,
    generate_person_code,
)


def clean(value):
    return str(value or "").strip()


def norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def leaf_name(key):
    return str(key).split("/")[-1]


def flatten_data(data, prefix=""):
    flat = {}
    if not isinstance(data, dict):
        return flat

    for key, value in data.items():
        full_key = f"{prefix}/{key}" if prefix else str(key)
        if isinstance(value, dict):
            flat.update(flatten_data(value, full_key))
        else:
            flat[full_key] = value
    return flat


def parsed_to_flat_dict(parsed):
    try:
        return flatten_data(parsed.to_dict())
    except Exception:
        return {}


def pick_field(keys, aliases):
    full_exact = {norm(k): k for k in keys}
    leaf_exact = {norm(leaf_name(k)): k for k in keys}

    for alias in aliases:
        alias_norm = norm(alias)
        if alias_norm in full_exact:
            return full_exact[alias_norm]
        if alias_norm in leaf_exact:
            return leaf_exact[alias_norm]

    for key in keys:
        key_leaf_norm = norm(leaf_name(key))
        key_full_norm = norm(key)
        for alias in aliases:
            alias_norm = norm(alias)
            if alias_norm and alias_norm in key_leaf_norm:
                return key
            if alias_norm and alias_norm in key_full_norm:
                return key

    return ""


def sanitize_person_code(value):
    value = clean(value)

    # Ignore raw UUID/hash values accidentally saved from Kobo/meta fields.
    if re.fullmatch(r"[a-f0-9]{32}", value.lower() or ""):
        return ""
    if value.lower().startswith("uuid:"):
        return ""

    return value


PERSON_CODE_ALIASES = [
    "person_code", "personcode", "person_uid", "personuid", "uid",
    "unique_person_id", "unique_person_code", "patient_id", "participant_id",
    "beneficiary_id", "member_id", "case_id",
]

NAME_ALIASES = [
    "full_name", "fullname", "name", "person_name", "patient_name",
    "participant_name", "beneficiary_name", "respondent_name", "Full_Name",
]

PHONE_ALIASES = [
    "phone", "phone_number", "phonenumber", "mobile", "mobile_number",
    "contact", "contact_number", "Phone_Number",
]

AGE_ALIASES = ["age", "Age", "person_age", "patient_age", "respondent_age"]

DOB_ALIASES = [
    "dob", "date_of_birth", "birth_date", "dateofbirth", "Date_of_Birth",
]

VILLAGE_ALIASES = [
    "village", "Village", "city", "town", "location", "address_village",
    "community", "hamlet",
]


def get_value(flat, key):
    if not key:
        return ""
    return clean(flat.get(key))


CORE_PERSON_FIELDS = [
    "person_code",
    "full_name",
    "phone",
    "age",
    "date_of_birth",
    "village",
]


SKIP_CARRY_FORWARD_NAMES = {
    "",
    "formhub/uuid",
    "meta/instanceID",
    "meta/rootUuid",
    "__version__",
    "_id",
    "_uuid",
    "_submission_time",
    "_submitted_by",
    "_validation_status",
    "_notes",
    "_tags",
    "_attachments",
    "_geolocation",
    "start",
    "end",
    "today",
    "deviceid",
    "person_link_key",
}


SKIP_CARRY_FORWARD_PREFIXES = (
    "_",
    "meta/",
    "lookup_",
)


NON_FILLABLE_TYPES = {
    "begin_group",
    "begin group",
    "end_group",
    "end group",
    "calculate",
    "note",
    "start",
    "end",
    "today",
    "deviceid",
}


def carry_key(raw_key):
    key = leaf_name(raw_key)
    key = re.sub(r"[^A-Za-z0-9_]+", "_", str(key or "").strip())
    key = re.sub(r"_+", "_", key).strip("_")
    return key


def carry_label(raw_key):
    label = carry_key(raw_key).replace("_", " ").strip()
    return label.title() if label else str(raw_key or "")


def is_empty_value(value):
    return value is None or str(value).strip() == ""


def carry_value(value):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value).strip()


def should_carry_field(raw_key, value):
    key = str(raw_key or "").strip()
    key_leaf = leaf_name(key)
    key_norm = key.lower()
    leaf_norm = key_leaf.lower()

    if is_empty_value(value):
        return False
    if key_norm in SKIP_CARRY_FORWARD_NAMES or leaf_norm in SKIP_CARRY_FORWARD_NAMES:
        return False
    if any(key_norm.startswith(prefix) or leaf_norm.startswith(prefix) for prefix in SKIP_CARRY_FORWARD_PREFIXES):
        return False
    return bool(carry_key(key))


def apply_identity_to_person(person, identity):
    """
    Keep the stable Person row enriched without overwriting existing values.
    The complete latest answer history remains available through
    build_person_carry_forward().
    """
    changed = False
    updates = {
        "full_name": clean(identity.get("full_name")),
        "phone": clean(identity.get("phone")),
        "age": clean(identity.get("age")),
        "date_of_birth": clean(identity.get("date_of_birth")),
        "village": clean(identity.get("village")),
    }

    for field, value in updates.items():
        if value and not clean(getattr(person, field, "")):
            setattr(person, field, value)
            changed = True

    if changed:
        person.save(update_fields=list(updates.keys()) + ["updated_at"])

    return changed


def get_mapping_for_asset(asset_uid, flat_keys):
    mapping, _ = FormFieldMapping.objects.get_or_create(asset_uid=asset_uid)
    changed = False

    if not mapping.name_field:
        mapping.name_field = pick_field(flat_keys, NAME_ALIASES)
        changed = True

    if not mapping.phone_field:
        mapping.phone_field = pick_field(flat_keys, PHONE_ALIASES)
        changed = True

    if not mapping.age_field:
        mapping.age_field = pick_field(flat_keys, AGE_ALIASES)
        changed = True

    if not mapping.dob_field:
        mapping.dob_field = pick_field(flat_keys, DOB_ALIASES)
        changed = True

    if not mapping.village_field:
        mapping.village_field = pick_field(flat_keys, VILLAGE_ALIASES)
        changed = True

    if changed:
        mapping.auto_create_person = True
        mapping.save()

    return mapping


def extract_identity(flat, mapping=None):
    keys = list(flat.keys())
    person_code_field = pick_field(keys, PERSON_CODE_ALIASES)

    if mapping:
        name_field = mapping.name_field or pick_field(keys, NAME_ALIASES)
        phone_field = mapping.phone_field or pick_field(keys, PHONE_ALIASES)
        age_field = mapping.age_field or pick_field(keys, AGE_ALIASES)
        dob_field = mapping.dob_field or pick_field(keys, DOB_ALIASES)
        village_field = mapping.village_field or pick_field(keys, VILLAGE_ALIASES)
    else:
        name_field = pick_field(keys, NAME_ALIASES)
        phone_field = pick_field(keys, PHONE_ALIASES)
        age_field = pick_field(keys, AGE_ALIASES)
        dob_field = pick_field(keys, DOB_ALIASES)
        village_field = pick_field(keys, VILLAGE_ALIASES)

    return {
        "person_code": sanitize_person_code(get_value(flat, person_code_field)),
        "full_name": get_value(flat, name_field),
        "phone": get_value(flat, phone_field),
        "age": get_value(flat, age_field),
        "date_of_birth": get_value(flat, dob_field),
        "village": get_value(flat, village_field),
        "fields": {
            "person_code": person_code_field,
            "full_name": name_field,
            "phone": phone_field,
            "age": age_field,
            "date_of_birth": dob_field,
            "village": village_field,
        },
    }


def find_person(identity):
    person_code = sanitize_person_code(identity.get("person_code"))
    full_name = clean(identity.get("full_name"))
    phone = clean(identity.get("phone"))
    dob = clean(identity.get("date_of_birth"))
    village = clean(identity.get("village"))

    if person_code:
        person = Person.objects.filter(person_code__iexact=person_code).first()
        if person:
            return person, "person_code_exact", 1.0

    if phone:
        person = Person.objects.filter(phone__iexact=phone).first()
        if person:
            return person, "phone_exact", 0.95

    if full_name and dob and village:
        person = Person.objects.filter(
            full_name__iexact=full_name,
            date_of_birth__iexact=dob,
            village__iexact=village,
        ).first()
        if person:
            return person, "name_dob_village_exact", 0.90

    if full_name and village:
        matches = Person.objects.filter(
            full_name__iexact=full_name,
            village__iexact=village,
        )
        if matches.count() == 1:
            return matches.first(), "name_village_single_match", 0.75

    if full_name and phone:
        person = Person.objects.filter(
            Q(full_name__iexact=full_name) & Q(phone__iexact=phone)
        ).first()
        if person:
            return person, "name_phone_exact", 0.90

    return None, "no_match", 0.0


def create_person_from_identity(identity, created_by=None):
    full_name = clean(identity.get("full_name"))
    phone = clean(identity.get("phone"))
    age = clean(identity.get("age"))
    dob = clean(identity.get("date_of_birth"))
    village = clean(identity.get("village"))

    person_code = sanitize_person_code(identity.get("person_code"))
    if not person_code:
        person_code = generate_person_code(full_name, dob, village)

    return Person.objects.create(
        person_code=person_code,
        full_name=full_name,
        phone=phone,
        age=age,
        date_of_birth=dob,
        village=village,
        created_by=created_by,
    )


def get_form_name(xform):
    try:
        return str(xform.title or xform.id_string or "")
    except Exception:
        return ""


def get_submission_id(parsed):
    for attr in ["instance_id", "id"]:
        try:
            value = getattr(parsed, attr, "")
            if value:
                return str(value)
        except Exception:
            pass

    try:
        return str(parsed.instance.id)
    except Exception:
        return ""


def get_submission_uuid(parsed):
    try:
        return str(parsed.instance.uuid)
    except Exception:
        return ""


def find_parsed_for_link(link):
    qs = ParsedInstance.objects.filter(instance__xform__id_string=link.asset_uid)

    if link.submission_id:
        submission_id = str(link.submission_id or "").strip()
        if submission_id.isdigit():
            parsed = qs.filter(instance_id=submission_id).order_by("-id").first()
            if parsed:
                return parsed

            parsed = qs.filter(id=submission_id).order_by("-id").first()
            if parsed:
                return parsed

    if link.submission_uuid:
        parsed = qs.filter(instance__uuid=link.submission_uuid).order_by("-id").first()
        if parsed:
            return parsed

    return None


def walk_asset_rows(content):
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


def get_target_form_fields(asset_uid):
    if not asset_uid:
        return []

    try:
        from kpi.models.asset import Asset
    except Exception:
        from kpi.models import Asset

    asset = Asset.objects.filter(uid=asset_uid).first()
    if not asset:
        return []

    fields = []
    for row in walk_asset_rows(getattr(asset, "content", {}) or {}):
        name = clean(row.get("name"))
        qtype = clean(row.get("type")).lower()
        if not name or qtype in NON_FILLABLE_TYPES:
            continue
        if qtype.startswith("begin") or qtype.startswith("end"):
            continue
        fields.append({
            "name": name,
            "key": carry_key(name),
            "label": clean(row.get("label")) or carry_label(name),
            "type": clean(row.get("type")),
        })

    return fields


def build_person_carry_forward(person, target_asset_uid="", max_links=100):
    values = {}
    timeline = []

    def set_value(key, value, source):
        safe_key = carry_key(key)
        if not safe_key or is_empty_value(value):
            return
        values[safe_key] = {
            "key": safe_key,
            "label": carry_label(key),
            "value": carry_value(value),
            "source": source,
        }

    set_value("person_code", person.person_code, {"type": "person_registry"})
    set_value("full_name", person.full_name, {"type": "person_registry"})
    set_value("phone", person.phone, {"type": "person_registry"})
    set_value("age", person.age, {"type": "person_registry"})
    set_value("date_of_birth", person.date_of_birth, {"type": "person_registry"})
    set_value("village", person.village, {"type": "person_registry"})

    links = person.linked_submissions.all().order_by("linked_at", "id")[:max_links]
    for link in links:
        source = {
            "type": "linked_submission",
            "form_name": link.form_name or "",
            "asset_uid": link.asset_uid or "",
            "submission_id": link.submission_id or "",
            "submission_uuid": link.submission_uuid or "",
            "linked_at": link.linked_at.isoformat() if link.linked_at else "",
        }
        parsed = find_parsed_for_link(link)
        row_count = 0

        if parsed:
            flat = parsed_to_flat_dict(parsed)
            for raw_key, value in flat.items():
                if not should_carry_field(raw_key, value):
                    continue
                set_value(raw_key, value, {**source, "field": raw_key})
                row_count += 1

        timeline.append({
            **source,
            "fields_carried": row_count,
        })

    autofill = {key: item["value"] for key, item in values.items()}
    target_fields = get_target_form_fields(target_asset_uid)
    target_prefill = {}
    target_matches = []

    for field in target_fields:
        value = autofill.get(field["key"], "")
        if value:
            target_prefill[field["name"]] = value
            target_matches.append({
                "field": field["name"],
                "label": field["label"],
                "type": field["type"],
                "value": value,
                "source": values[field["key"]]["source"],
            })

    return {
        "person": {
            "person_code": person.person_code or "",
            "full_name": person.full_name or "",
            "phone": person.phone or "",
            "age": person.age or "",
            "date_of_birth": str(person.date_of_birth or ""),
            "village": person.village or "",
        },
        "autofill": autofill,
        "fields": list(values.values()),
        "timeline": timeline,
        "target_asset_uid": target_asset_uid or "",
        "target_prefill": target_prefill,
        "target_matches": target_matches,
    }


def link_one_submission(parsed, xform, auto_create=True):
    asset_uid = clean(getattr(xform, "id_string", "")) or clean(getattr(xform, "uuid", ""))
    submission_id = get_submission_id(parsed)

    if not asset_uid or not submission_id:
        return "skipped_missing_ids"

    flat = parsed_to_flat_dict(parsed)
    if not flat:
        return "skipped_no_data"

    mapping = get_mapping_for_asset(asset_uid, list(flat.keys()))
    identity = extract_identity(flat, mapping)

    existing_link = LinkedSubmission.objects.filter(
        asset_uid=asset_uid,
        submission_id=submission_id,
    ).select_related("person").first()
    if existing_link:
        apply_identity_to_person(existing_link.person, identity)
        return "already_linked"

    has_identity = any([
        identity.get("person_code"),
        identity.get("full_name"),
        identity.get("phone"),
        identity.get("date_of_birth"),
        identity.get("village"),
    ])

    if not has_identity:
        return "skipped_no_identity"

    with transaction.atomic():
        person, reason, confidence = find_person(identity)

        if person is None:
            if not auto_create:
                return "skipped_no_match"
            person = create_person_from_identity(identity)
            reason = "auto_created_person"
            confidence = 0.70
        else:
            apply_identity_to_person(person, identity)

        LinkedSubmission.objects.get_or_create(
            asset_uid=asset_uid,
            submission_id=submission_id,
            defaults={
                "person": person,
                "submission_uuid": get_submission_uuid(parsed),
                "form_name": get_form_name(xform),
                "link_status": "linked",
                "link_confidence": confidence,
                "link_reason": reason,
            },
        )

    return reason


def sync_all_forms(limit_forms=None, limit_submissions=None, stdout=None):
    stats = {
        "forms_seen": 0,
        "submissions_seen": 0,
        "linked_or_existing": 0,
        "auto_created": 0,
        "already_linked": 0,
        "skipped": 0,
        "errors": 0,
        "reasons": {},
    }

    xforms = XForm.objects.all().order_by("id")
    if limit_forms:
        xforms = xforms[:limit_forms]

    for xform in xforms:
        stats["forms_seen"] += 1
        asset_uid = clean(getattr(xform, "id_string", "")) or clean(getattr(xform, "uuid", ""))

        try:
            submissions = ParsedInstance.objects.filter(instance__xform=xform).order_by("id")
            if limit_submissions:
                submissions = submissions[:limit_submissions]

            for parsed in submissions:
                stats["submissions_seen"] += 1

                try:
                    result = link_one_submission(parsed, xform, auto_create=True)
                    stats["reasons"][result] = stats["reasons"].get(result, 0) + 1

                    if result == "already_linked":
                        stats["already_linked"] += 1
                    elif result.startswith("skipped"):
                        stats["skipped"] += 1
                    else:
                        stats["linked_or_existing"] += 1
                        if result == "auto_created_person":
                            stats["auto_created"] += 1

                except Exception as e:
                    stats["errors"] += 1
                    if stdout:
                        stdout.write(f"ERROR submission form={asset_uid}: {e}")

        except Exception as e:
            stats["errors"] += 1
            if stdout:
                stdout.write(f"ERROR form={asset_uid}: {e}")

    return stats
