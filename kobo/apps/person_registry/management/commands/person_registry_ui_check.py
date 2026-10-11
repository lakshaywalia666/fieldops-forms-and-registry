
from django.core.management.base import BaseCommand
from django.test import Client
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = "Smoke-check custom Person Registry UI pages for responsive shell and response status"

    def handle(self, *args, **options):
        User = get_user_model()
        user = User.objects.filter(username="super_admin").first() or User.objects.filter(is_superuser=True).first()
        if not user:
            self.stdout.write("BAD no admin user found")
            return

        client = Client(HTTP_HOST="kf.192-168-1-18.nip.io")
        client.force_login(user)

        pages = [
            "/api/v2/person-registry/start/",
            "/api/v2/person-registry/ui/",
            "/api/v2/person-registry/dashboard/",
            "/api/v2/person-registry/advanced/",
            "/api/v2/person-registry/analytics/",
            "/api/v2/person-registry/form-map/",
            "/api/v2/person-registry/smart-form-designer/",
            "/api/v2/person-registry/smart-forms/",
            "/api/v2/person-registry/future-forms/",
            "/api/v2/person-registry/autofill-admin/",
            "/api/v2/person-registry/automation/",
            "/api/v2/person-registry/form-admin/",
            "/api/v2/person-registry/data-quality/",
            "/api/v2/person-registry/system-status/",
            "/api/v2/person-registry/person-search/",
            "/api/v2/person-registry/people/P-TEST-20000101-TESTVI-D739/profile/",
            "/api/v2/person-registry/people/P-TEST-20000101-TESTVI-D739/quick-fill/",
        ]

        self.stdout.write("PERSON REGISTRY UI CHECK")
        self.stdout.write("========================")

        for path in pages:
            try:
                resp = client.get(path, HTTP_HOST="kf.192-168-1-18.nip.io")
                body = resp.content or b""
                mobile = b'viewport' in body
                shell = b'app-shell' in body or b'FieldOps Registry' in body
                overflow = b'ui-width-hotfix-final' in body or b'table-scroll' in body

                status = "OK" if resp.status_code < 400 else "BAD"
                self.stdout.write(
                    f"{status} {resp.status_code} mobile={mobile} shell={shell} width_fix={overflow} {path}"
                )
            except Exception as e:
                self.stdout.write(f"BAD EXCEPTION {path}: {type(e).__name__}: {e}")
