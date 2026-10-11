
import inspect
from django.core.management.base import BaseCommand
from kpi.models.asset import Asset


TARGET_NAMES = [
    "Final Person Registration",
    "Final Follow Up",
    "Final Lab Report",
    "Final Consent",
    "Final Assessment",
]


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
        result = method(**kwargs)
        return True, f"deployed kwargs={kwargs} result={result}"
    except TypeError:
        result = method()
        return True, f"deployed no args result={result}"


class Command(BaseCommand):
    help = "Deploy latest final person registry forms"

    def handle(self, *args, **options):
        deployed = 0

        for name in TARGET_NAMES:
            asset = Asset.objects.filter(
                owner__username="super_admin",
                name=name,
                asset_type="survey",
            ).order_by("-date_created").first()

            if not asset:
                self.stdout.write(f"MISSING: {name}")
                continue

            self.stdout.write(f"ASSET: {name} {asset.uid}")

            try:
                ok, msg = deploy_asset(asset)
                self.stdout.write(f"Deploy result: {ok} {msg}")
                deployed += 1
            except Exception as e:
                self.stdout.write(f"Deploy failed: {type(e).__name__}: {e}")

        self.stdout.write(f"DONE deployed={deployed}")
