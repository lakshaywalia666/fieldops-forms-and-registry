
import inspect
import traceback

from django.core.management.base import BaseCommand
from kpi.models.asset import Asset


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
        return method(**kwargs)
    except TypeError:
        return method()


class Command(BaseCommand):
    help = "Debug deploy latest Smart Designer form"

    def add_arguments(self, parser):
        parser.add_argument("--uid", default="")

    def handle(self, *args, **options):
        uid = options["uid"]

        if uid:
            asset = Asset.objects.filter(uid=uid).first()
        else:
            asset = Asset.objects.filter(asset_type="survey").order_by("-date_created").first()

        if not asset:
            self.stdout.write("No asset found")
            return

        self.stdout.write(f"Trying deploy asset: {asset.name} uid={asset.uid} status={asset.deployment_status}")
        self.stdout.write("")
        self.stdout.write("Survey rows:")
        for i, row in enumerate((asset.content or {}).get("survey", []), start=1):
            self.stdout.write(f"{i}: {row}")

        self.stdout.write("")
        self.stdout.write("Choices:")
        for i, row in enumerate((asset.content or {}).get("choices", []), start=1):
            self.stdout.write(f"{i}: {row}")

        self.stdout.write("")
        self.stdout.write("Settings:")
        self.stdout.write(str((asset.content or {}).get("settings", {})))

        try:
            deploy_asset(asset)
            asset.refresh_from_db()
            self.stdout.write("")
            self.stdout.write(f"DEPLOY OK status={asset.deployment_status}")
        except Exception:
            self.stdout.write("")
            self.stdout.write("DEPLOY FAILED")
            self.stdout.write(traceback.format_exc())
