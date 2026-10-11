
from django.core.management.base import BaseCommand


FINAL_FORMS = [
    "Final Person Registration",
    "Final Follow Up",
    "Final Lab Report",
    "Final Consent",
    "Final Assessment",
]


class Command(BaseCommand):
    help = "Check all Person Registry integrations"

    def ok(self, name, detail=""):
        self.stdout.write(f"OK   {name} {detail}".rstrip())

    def warn(self, name, detail=""):
        self.stdout.write(f"WARN {name} {detail}".rstrip())

    def fail(self, name, detail=""):
        self.stdout.write(f"FAIL {name} {detail}".rstrip())

    def handle(self, *args, **options):
        self.stdout.write("PERSON REGISTRY INTEGRATION DOCTOR")
        self.stdout.write("==================================")

        try:
            from django.core.management import call_command
            call_command("check")
            self.ok("Django check")
        except Exception as e:
            self.fail("Django check", str(e))

        try:
            from kobo.apps.person_registry.models import Person, LinkedSubmission, FormFieldMapping
            self.ok("Person Registry models")
            self.stdout.write(f"     People: {Person.objects.count()}")
            self.stdout.write(f"     Linked submissions: {LinkedSubmission.objects.count()}")
            self.stdout.write(f"     Field mappings: {FormFieldMapping.objects.count()}")
        except Exception as e:
            self.fail("Person Registry models", str(e))

        try:
            from kpi.models.asset import Asset
            for name in FINAL_FORMS:
                asset = Asset.objects.filter(
                    owner__username="super_admin",
                    name=name,
                    asset_type="survey",
                ).order_by("-date_created").first()

                if asset:
                    self.ok(f"Asset {name}", f"uid={asset.uid} status={asset.deployment_status}")
                else:
                    self.warn(f"Asset {name}", "missing")
        except Exception as e:
            self.fail("KPI assets", str(e))

        try:
            from kobo.apps.openrosa.apps.logger.models import XForm
            from kobo.apps.openrosa.apps.viewer.models.parsed_instance import ParsedInstance

            self.ok("XForms")
            self.stdout.write(f"     XForms: {XForm.objects.count()}")
            self.stdout.write(f"     Parsed submissions: {ParsedInstance.objects.count()}")

            for x in XForm.objects.all().order_by("id"):
                c = ParsedInstance.objects.filter(instance__xform=x).count()
                self.stdout.write(f"     {x.id} {x.title} {x.id_string} submissions={c}")
        except Exception as e:
            self.fail("XForms/submissions", str(e))

        try:
            from django.urls import reverse
            route_names = [
                "person_registry:person-registry-start",
                "person_registry:person-analytics",
                "person_registry:person-registry-advanced",
                "person_registry:form-admin-dashboard",
                "person_registry:person-sync-now",
                "person_registry:person-system-status",
            ]
            for r in route_names:
                try:
                    self.ok("Route", f"{r} -> {reverse(r)}")
                except Exception as e:
                    self.warn("Route", f"{r} missing: {e}")
        except Exception as e:
            self.warn("Route checks skipped", str(e))

        try:
            import importlib
            importlib.import_module("kobo.apps.person_registry.auto_engine")
            self.ok("Auto engine import")
        except Exception as e:
            self.fail("Auto engine import", str(e))

        self.stdout.write("")
        self.stdout.write("Doctor complete.")
