
from io import StringIO
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand


FINAL_FORM_MAP = {
    "registration": "Final Person Registration",
    "followup": "Final Follow Up",
    "lab": "Final Lab Report",
    "consent": "Final Consent",
    "assessment": "Final Assessment",
}


class Command(BaseCommand):
    help = "Automatically repair and sync the Person Registry system"

    def add_arguments(self, parser):
        parser.add_argument("--no-create", action="store_true")
        parser.add_argument("--no-deploy", action="store_true")
        parser.add_argument("--no-sync", action="store_true")

    def ensure_users(self):
        User = get_user_model()

        for g in ["field_worker", "supervisor", "manager", "super_admin"]:
            Group.objects.get_or_create(name=g)

        def upsert(username, password, group_name, is_super=False):
            u, _ = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@local.test"},
            )
            u.set_password(password)
            u.is_active = True
            u.is_staff = is_super
            u.is_superuser = is_super
            u.save()
            u.groups.add(Group.objects.get(name=group_name))

        upsert("super_admin", "hello", "super_admin", True)
        upsert("manager1", "hello", "manager", False)
        upsert("worker2", "hello", "field_worker", False)

    def ensure_forms(self):
        from kpi.models.asset import Asset

        created = 0

        for form_type, form_name in FINAL_FORM_MAP.items():
            exists = Asset.objects.filter(
                owner__username="super_admin",
                name=form_name,
                asset_type="survey",
            ).exists()

            if not exists:
                call_command(
                    "create_linked_kobo_form",
                    form_name=form_name,
                    form_type=form_type,
                    username="super_admin",
                )
                created += 1

        return created

    def handle(self, *args, **options):
        self.stdout.write("PERSON REGISTRY AUTOPILOT")
        self.stdout.write("=========================")

        self.ensure_users()
        self.stdout.write("OK users/groups ensured")

        if not options["no_create"]:
            created = self.ensure_forms()
            self.stdout.write(f"OK missing final forms created: {created}")

        if not options["no_deploy"]:
            out = StringIO()
            call_command("deploy_person_registry_assets", stdout=out)
            self.stdout.write("OK deploy command completed")
            self.stdout.write(out.getvalue())

        if not options["no_sync"]:
            out = StringIO()
            call_command("auto_sync_person_registry", stdout=out)
            self.stdout.write("OK auto-sync completed")
            self.stdout.write(out.getvalue())

        out = StringIO()
        call_command("person_registry_doctor", stdout=out)
        self.stdout.write(out.getvalue())

        self.stdout.write("AUTOPILOT COMPLETE")
