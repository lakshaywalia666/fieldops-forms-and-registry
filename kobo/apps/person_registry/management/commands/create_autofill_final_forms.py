
import inspect
import time

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand

from kpi.models.asset import Asset


FORM_TYPES = {
    "registration": "Final Person Registration",
    "followup": "Final Follow Up",
    "lab": "Final Lab Report",
    "consent": "Final Consent",
    "assessment": "Final Assessment",
}


def deploy_asset(asset):
    method = asset.deploy
    sig = inspect.signature(method)
    kwargs = {}

    for name in sig.parameters:
        if name in ["backend", "backend_name", "backend_id"]:
            kwargs[name] = "kobocat"
        elif name in ["active", "make_active"]:
            kwargs[name] = True

    try:
        return method(**kwargs)
    except TypeError:
        return method()


def base_choices():
    return [
        {"list_name": "person_mode", "name": "existing", "label": "Existing person"},
        {"list_name": "person_mode", "name": "new", "label": "New person"},
        {"list_name": "yes_no", "name": "yes", "label": "Yes"},
        {"list_name": "yes_no", "name": "no", "label": "No"},
        {"list_name": "gender", "name": "male", "label": "Male"},
        {"list_name": "gender", "name": "female", "label": "Female"},
        {"list_name": "gender", "name": "other", "label": "Other"},
    ]


def identity_survey_rows():
    return [
        {
            "type": "begin_group",
            "name": "person_identity",
            "label": "Person Identity",
        },
        {
            "type": "select_one person_mode",
            "name": "person_mode",
            "label": "Are you filling for an existing person or a new person?",
            "required": "yes",
            "default": "existing",
        },
        {
            "type": "text",
            "name": "person_code",
            "label": "Existing Person Code",
            "hint": "Open the person in our dashboard and copy/scan the person code. Other identity fields will autofill.",
            "relevant": "${person_mode} = 'existing'",
            "required": "yes",
        },
        {
            "type": "calculate",
            "name": "lookup_full_name",
            "calculation": "pulldata('people_lookup','full_name','person_code',${person_code})",
        },
        {
            "type": "calculate",
            "name": "lookup_phone",
            "calculation": "pulldata('people_lookup','phone','person_code',${person_code})",
        },
        {
            "type": "calculate",
            "name": "lookup_date_of_birth",
            "calculation": "pulldata('people_lookup','date_of_birth','person_code',${person_code})",
        },
        {
            "type": "calculate",
            "name": "lookup_age",
            "calculation": "pulldata('people_lookup','age','person_code',${person_code})",
        },
        {
            "type": "calculate",
            "name": "lookup_village",
            "calculation": "pulldata('people_lookup','village','person_code',${person_code})",
        },
        {
            "type": "note",
            "name": "existing_person_found",
            "label": "Autofilled: ${lookup_full_name} | ${lookup_phone} | ${lookup_village}",
            "relevant": "${person_mode} = 'existing' and ${lookup_full_name} != ''",
        },
        {
            "type": "note",
            "name": "existing_person_not_found",
            "label": "No matching person found. Check the person code or choose New person.",
            "relevant": "${person_mode} = 'existing' and ${person_code} != '' and ${lookup_full_name} = ''",
        },
        {
            "type": "begin_group",
            "name": "new_person_details",
            "label": "New Person Details",
            "relevant": "${person_mode} = 'new'",
        },
        {
            "type": "text",
            "name": "new_full_name",
            "label": "Full Name",
            "required": "yes",
        },
        {
            "type": "text",
            "name": "new_phone",
            "label": "Phone",
        },
        {
            "type": "date",
            "name": "new_date_of_birth",
            "label": "Date of Birth",
        },
        {
            "type": "integer",
            "name": "new_age",
            "label": "Age",
        },
        {
            "type": "text",
            "name": "new_village",
            "label": "Village",
            "required": "yes",
        },
        {
            "type": "end_group",
            "name": "end_new_person_details",
        },
        {
            "type": "calculate",
            "name": "full_name",
            "calculation": "if(${person_mode}='existing', ${lookup_full_name}, ${new_full_name})",
        },
        {
            "type": "calculate",
            "name": "phone",
            "calculation": "if(${person_mode}='existing', ${lookup_phone}, ${new_phone})",
        },
        {
            "type": "calculate",
            "name": "date_of_birth",
            "calculation": "if(${person_mode}='existing', ${lookup_date_of_birth}, ${new_date_of_birth})",
        },
        {
            "type": "calculate",
            "name": "age",
            "calculation": "if(${person_mode}='existing', ${lookup_age}, ${new_age})",
        },
        {
            "type": "calculate",
            "name": "village",
            "calculation": "if(${person_mode}='existing', ${lookup_village}, ${new_village})",
        },
        {
            "type": "note",
            "name": "resolved_person_summary",
            "label": "Linked person: ${full_name} | ${phone} | ${village}",
        },
        {
            "type": "calculate",
            "name": "person_link_key",
            "calculation": "concat(${person_code}, '|', ${phone}, '|', ${full_name}, '|', ${date_of_birth}, '|', ${village})",
        },
        {
            "type": "end_group",
            "name": "end_person_identity",
        },
    ]


def detail_rows(form_type):
    rows = [
        {"type": "begin_group", "name": "form_details", "label": "Form Details"},
    ]

    if form_type == "registration":
        rows += [
            {"type": "select_one gender", "name": "gender", "label": "Gender"},
            {"type": "text", "name": "address", "label": "Address"},
            {"type": "text", "name": "primary_complaint", "label": "Primary Complaint"},
        ]

    elif form_type == "followup":
        rows += [
            {"type": "date", "name": "visit_date", "label": "Visit Date", "required": "yes"},
            {"type": "text", "name": "current_status", "label": "Current Status"},
            {"type": "text", "name": "medicine_used", "label": "Medicine Used"},
            {"type": "date", "name": "next_followup_date", "label": "Next Follow-up Date"},
        ]

    elif form_type == "lab":
        rows += [
            {"type": "date", "name": "test_date", "label": "Test Date", "required": "yes"},
            {"type": "text", "name": "test_name", "label": "Test Name"},
            {"type": "text", "name": "test_result", "label": "Test Result"},
            {"type": "image", "name": "report_file", "label": "Report File / Photo"},
        ]

    elif form_type == "consent":
        rows += [
            {"type": "date", "name": "consent_date", "label": "Consent Date", "required": "yes"},
            {"type": "select_one yes_no", "name": "consent_given", "label": "Consent Given?", "required": "yes"},
            {"type": "image", "name": "signature", "label": "Signature", "appearance": "signature"},
        ]

    else:
        rows += [
            {"type": "date", "name": "assessment_date", "label": "Assessment Date", "required": "yes"},
            {"type": "text", "name": "assessment_type", "label": "Assessment Type"},
            {"type": "text", "name": "assessment_result", "label": "Assessment Result"},
            {"type": "text", "name": "notes", "label": "Notes"},
        ]

    rows.append({"type": "end_group", "name": "end_form_details"})
    return rows


def make_content(form_name, form_type):
    version = str(int(time.time()))

    return {
        "survey": identity_survey_rows() + detail_rows(form_type),
        "choices": base_choices(),
        "settings": {
            "form_title": form_name,
            "form_id": form_name.lower().replace(" ", "_") + "_" + version,
            "version": version,
        },
    }


class Command(BaseCommand):
    help = "Create and deploy autofill-ready Final forms using people_lookup.csv pulldata"

    def add_arguments(self, parser):
        parser.add_argument("--form-type", choices=list(FORM_TYPES.keys()))
        parser.add_argument("--username", default="super_admin")
        parser.add_argument("--no-deploy", action="store_true")

    def handle(self, *args, **options):
        User = get_user_model()
        user = User.objects.get(username=options["username"])

        selected = [options["form_type"]] if options["form_type"] else list(FORM_TYPES.keys())

        created = 0
        deployed = 0

        for form_type in selected:
            form_name = FORM_TYPES[form_type]
            content = make_content(form_name, form_type)

            asset = Asset.objects.create(
                owner=user,
                asset_type="survey",
                name=form_name,
                content=content,
            )
            asset.save()
            created += 1

            self.stdout.write(f"Created autofill form: {form_name} uid={asset.uid}")

            if not options["no_deploy"]:
                deploy_asset(asset)
                deployed += 1
                self.stdout.write(f"Deployed: {form_name} uid={asset.uid}")

        if not options["no_deploy"]:
            call_command("refresh_people_lookup_csv")

        self.stdout.write(f"DONE created={created} deployed={deployed}")
