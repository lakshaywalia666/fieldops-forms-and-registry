from django.core.management.base import BaseCommand
from openpyxl import Workbook
from pathlib import Path
import re


def clean_filename(value):
    value = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(value or "").strip())
    return value.strip("_") or "linked_form"


def row(qtype, name="", label="", appearance="", hint="", calculation="", relevant="", required="", readonly=""):
    return [qtype, name, label, appearance, hint, calculation, relevant, required, readonly]


def add_person_block(survey):
    survey.append(row("begin group", "person_identity", "Person Identity", appearance="field-list"))

    survey.append(row(
        "text",
        "person_code",
        "Person UID / Person Code",
        hint="For existing person, type/scan UID. For new person, leave blank."
    ))

    survey.append(row("text", "full_name", "Full Name", hint="Auto-link uses this if UID is missing.", required="yes"))
    survey.append(row("text", "phone", "Phone Number", hint="Auto-link uses phone first after UID."))
    survey.append(row("date", "date_of_birth", "Date of Birth", hint="Improves matching accuracy."))
    survey.append(row("integer", "age", "Age"))
    survey.append(row("text", "village", "Village / Location", hint="Auto-link uses name + village if needed.", required="yes"))

    survey.append(row(
        "calculate",
        "person_link_key",
        calculation="concat(${person_code}, '|', ${phone}, '|', ${full_name}, '|', ${date_of_birth}, '|', ${village})"
    ))

    survey.append(row("end group"))


class Command(BaseCommand):
    help = "Create final automatic person-linked XLSForm without media CSV dependency"

    def add_arguments(self, parser):
        parser.add_argument("--form-name", required=True)
        parser.add_argument("--form-type", default="registration")
        parser.add_argument("--output-dir", default="/tmp")

    def handle(self, *args, **options):
        form_name = options["form_name"]
        form_type = options["form_type"]
        output_dir = Path(options["output_dir"])
        output_dir.mkdir(parents=True, exist_ok=True)

        filename = clean_filename(form_name) + ".xlsx"
        output_path = output_dir / filename

        wb = Workbook()
        survey = wb.active
        survey.title = "survey"

        survey.append([
            "type", "name", "label", "appearance", "hint",
            "calculation", "relevant", "required", "readonly"
        ])

        survey.append(row("start", "start"))
        survey.append(row("end", "end"))
        survey.append(row("today", "today"))
        survey.append(row("deviceid", "deviceid"))

        add_person_block(survey)

        survey.append(row("begin group", "form_details", "Form Details"))

        if form_type == "registration":
            survey.append(row("select_one gender", "gender", "Gender"))
            survey.append(row("text", "address", "Address"))
            survey.append(row("text", "primary_complaint", "Primary Complaint / Notes"))

        elif form_type == "followup":
            survey.append(row("date", "visit_date", "Visit Date", required="yes"))
            survey.append(row("text", "current_status", "Current Status"))
            survey.append(row("text", "medicine_used", "Medicine Used"))
            survey.append(row("date", "next_followup_date", "Next Follow-up Date"))

        elif form_type == "lab":
            survey.append(row("date", "test_date", "Test Date", required="yes"))
            survey.append(row("text", "test_name", "Test Name", required="yes"))
            survey.append(row("text", "test_result", "Test Result"))
            survey.append(row("file", "report_file", "Upload Report"))

        elif form_type == "consent":
            survey.append(row("date", "consent_date", "Consent Date", required="yes"))
            survey.append(row("select_one yes_no", "consent_given", "Consent Given?", required="yes"))
            survey.append(row("image", "signature", "Signature", appearance="signature"))

        else:
            survey.append(row("text", "notes", "Notes"))

        survey.append(row("end group"))

        choices = wb.create_sheet("choices")
        choices.append(["list_name", "name", "label"])
        choices.append(["gender", "male", "Male"])
        choices.append(["gender", "female", "Female"])
        choices.append(["gender", "other", "Other"])
        choices.append(["yes_no", "yes", "Yes"])
        choices.append(["yes_no", "no", "No"])

        settings = wb.create_sheet("settings")
        settings.append(["form_title", "form_id", "version"])
        settings.append([form_name, clean_filename(form_name), "v1"])

        wb.save(output_path)
        self.stdout.write(str(output_path))
