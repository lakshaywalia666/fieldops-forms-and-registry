import base64
import re
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand

from kpi.models import ImportTask
from kpi.tasks import import_in_background


def clean_filename(value):
    value = re.sub(r"[^a-zA-Z0-9_-]+", "_", value.strip())
    return value.strip("_") or "linked_form"


class Command(BaseCommand):
    help = "Create a linked XLSForm and import it into Kobo as a real project"

    def add_arguments(self, parser):
        parser.add_argument("--form-name", required=True)
        parser.add_argument("--form-type", default="registration")
        parser.add_argument("--username", default="super_admin")

    def handle(self, *args, **options):
        form_name = options["form_name"]
        form_type = options["form_type"]
        username = options["username"]

        User = get_user_model()
        user = User.objects.get(username=username)

        output_dir = Path(tempfile.mkdtemp(prefix="linked_kobo_form_"))

        call_command(
            "create_linked_xlsform",
            form_name=form_name,
            form_type=form_type,
            output_dir=str(output_dir),
        )

        filename = clean_filename(form_name) + ".xlsx"
        xlsx_path = output_dir / filename

        if not xlsx_path.exists():
            raise RuntimeError(f"Generated XLSForm not found: {xlsx_path}")

        encoded_xlsx = base64.b64encode(xlsx_path.read_bytes()).decode("utf-8")

        import_task = ImportTask.objects.create(
            user=user,
            data={
                "library": False,
                "filename": filename,
                "base64Encoded": encoded_xlsx,
                "desired_type": "survey",
                "ip_address": "127.0.0.1",
                "source": "People Registry Linked Form Creator",
            },
        )

        # Run synchronously for prototype, so we can immediately see result.
        import_in_background(import_task_uid=import_task.uid)

        import_task.refresh_from_db()

        self.stdout.write("LINKED KOBO FORM IMPORT COMPLETE")
        self.stdout.write(f"Form name: {form_name}")
        self.stdout.write(f"Form type: {form_type}")
        self.stdout.write(f"Import task UID: {import_task.uid}")
        self.stdout.write(f"Import status: {import_task.status}")
        self.stdout.write(f"Messages: {import_task.messages}")
