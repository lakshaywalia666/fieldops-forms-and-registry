
from django.core.management import call_command
from django.core.management.base import BaseCommand


FORM_MAP = {
    "registration": "Final Person Registration",
    "followup": "Final Follow Up",
    "lab": "Final Lab Report",
    "consent": "Final Consent",
}


class Command(BaseCommand):
    help = "Create and deploy a new active version of one Final person registry form"

    def add_arguments(self, parser):
        parser.add_argument("--form-type", required=True, choices=list(FORM_MAP.keys()))
        parser.add_argument("--username", default="super_admin")

    def handle(self, *args, **options):
        form_type = options["form_type"]
        username = options["username"]
        form_name = FORM_MAP[form_type]

        self.stdout.write(f"Creating new active version: {form_name}")
        call_command(
            "create_linked_kobo_form",
            form_name=form_name,
            form_type=form_type,
            username=username,
        )

        self.stdout.write("Deploying latest Final forms...")
        call_command("deploy_person_registry_assets")
        self.stdout.write("Done.")
