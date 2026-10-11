
from io import StringIO
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create/deploy autofill forms, refresh lookup CSV, attach media, and sync"

    def handle(self, *args, **options):
        self.stdout.write("PERSON REGISTRY AUTOFILL AUTOPILOT")
        self.stdout.write("==================================")

        out = StringIO()
        call_command("create_autofill_final_forms", stdout=out)
        self.stdout.write(out.getvalue())

        out = StringIO()
        call_command("refresh_people_lookup_csv", stdout=out)
        self.stdout.write(out.getvalue())

        out = StringIO()
        call_command("auto_sync_person_registry", stdout=out)
        self.stdout.write(out.getvalue())

        self.stdout.write("AUTOFILL AUTOPILOT COMPLETE")
