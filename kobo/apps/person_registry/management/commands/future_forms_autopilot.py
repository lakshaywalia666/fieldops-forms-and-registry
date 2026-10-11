
from io import StringIO

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Production future-form automation: register active forms, refresh CSV, sync, doctor"

    def handle(self, *args, **options):
        self.stdout.write("PRODUCTION FUTURE FORMS AUTOPILOT")
        self.stdout.write("=================================")

        for command in [
            "register_person_linked_forms",
            "refresh_people_lookup_csv",
            "auto_sync_person_registry",
            "person_registry_doctor",
        ]:
            out = StringIO()
            call_command(command, stdout=out)
            self.stdout.write(out.getvalue())

        self.stdout.write("PRODUCTION FUTURE FORMS AUTOPILOT COMPLETE")
