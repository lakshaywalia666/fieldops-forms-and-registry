
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Show active and legacy person registry form versions"

    def handle(self, *args, **options):
        from kpi.models.asset import Asset
        from kobo.apps.openrosa.apps.logger.models import XForm
        from kobo.apps.openrosa.apps.viewer.models.parsed_instance import ParsedInstance

        names = [
            "Final Person Registration",
            "Final Follow Up",
            "Final Lab Report",
            "Final Consent",
            "Auto Person Registration",
            "Auto Follow Up",
            "Auto Lab Report",
            "Auto Consent",
            "Universal Person Registration",
            "Universal Follow Up",
            "Universal Lab Report",
            "Universal Consent",
        ]

        for name in names:
            assets = Asset.objects.filter(
                owner__username="super_admin",
                name=name,
                asset_type="survey",
            ).order_by("-date_created")

            if not assets.exists():
                continue

            self.stdout.write("")
            self.stdout.write(name)
            self.stdout.write("-" * len(name))

            total = assets.count()
            for index, asset in enumerate(assets[:20], start=1):
                xform = XForm.objects.filter(id_string=asset.uid).first()
                submissions = ParsedInstance.objects.filter(instance__xform=xform).count() if xform else 0
                use = "ACTIVE" if name.startswith("Final") and index == 1 else "legacy"
                self.stdout.write(
                    f"v{total-index+1} {use} uid={asset.uid} status={asset.deployment_status} submissions={submissions}"
                )
