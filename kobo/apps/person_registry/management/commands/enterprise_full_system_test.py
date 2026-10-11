
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Run full enterprise system test"

    def handle(self, *args, **options):
        from django.contrib.auth import get_user_model
        from kobo.apps.person_registry.views import _eg_run_full_system_tests
        from kobo.apps.person_registry.models import SystemTestRun

        User = get_user_model()
        user = User.objects.filter(username="super_admin").first() or User.objects.filter(is_superuser=True).first()
        status, results = _eg_run_full_system_tests(user)

        ok = sum(1 for r in results if r["ok"])
        summary = f"{ok}/{len(results)} tests passed"
        SystemTestRun.objects.create(run_by=user, status=status, summary=summary, results=results)

        self.stdout.write("ENTERPRISE FULL SYSTEM TEST")
        self.stdout.write("===========================")
        self.stdout.write(summary)
        self.stdout.write(f"Status: {status}")
        for r in results:
            self.stdout.write(("OK   " if r["ok"] else "FAIL ") + r["name"] + " :: " + r.get("details", "")[:200])
