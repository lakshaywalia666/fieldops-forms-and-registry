import json
from pathlib import Path
from django.core.management import call_command
from django.core.management.base import BaseCommand
from kpi.models.asset import Asset
from kobo.apps.openrosa.apps.logger.models import XForm
from kobo.apps.person_registry.models import FormFieldMapping

GRAPH_PATH = Path("/srv/src/kpi/kobo/apps/person_registry/generated/form_graph.json")

PREFERRED = [
    "Final Person Registration",
    "Final Follow Up",
    "Final Lab Report",
    "Final Consent",
    "Final Assessment",
]

def latest_deployed_asset(name):
    assets = Asset.objects.filter(asset_type="survey", name=name).order_by("-date_created")
    for asset in assets:
        if XForm.objects.filter(id_string=asset.uid).exists():
            return asset
    return None

class Command(BaseCommand):
    help = "Clean form graph to latest production forms and deployed Smart forms only"

    def handle(self, *args, **options):
        GRAPH_PATH.parent.mkdir(parents=True, exist_ok=True)

        old = {"nodes": [], "edges": []}
        if GRAPH_PATH.exists():
            try:
                old = json.loads(GRAPH_PATH.read_text() or "{}")
            except Exception:
                pass

        old_pos = {
            n.get("uid"): {"x": n.get("x", 100), "y": n.get("y", 100)}
            for n in old.get("nodes", [])
            if n.get("uid")
        }

        nodes = []
        edges = []
        keep_uids = []
        x = 120
        y = 170
        previous = None

        for name in PREFERRED:
            asset = latest_deployed_asset(name)
            if not asset:
                self.stdout.write(f"SKIP no deployed latest form: {name}")
                continue

            pos = old_pos.get(asset.uid, {"x": x, "y": y})
            nodes.append({
                "uid": asset.uid,
                "name": asset.name,
                "x": pos["x"],
                "y": pos["y"],
                "type": "production",
            })
            keep_uids.append(asset.uid)

            if previous:
                edges.append({"from": previous, "to": asset.uid, "label": "workflow"})

            previous = asset.uid
            x += 360

        root_uid = keep_uids[0] if keep_uids else None
        sx = 120
        sy = 480

        smart_assets = Asset.objects.filter(
            asset_type="survey",
            name__istartswith="Smart",
        ).order_by("-date_created")

        for asset in smart_assets:
            if not XForm.objects.filter(id_string=asset.uid).exists():
                continue

            pos = old_pos.get(asset.uid, {"x": sx, "y": sy})
            nodes.append({
                "uid": asset.uid,
                "name": asset.name,
                "x": pos["x"],
                "y": pos["y"],
                "type": "smart",
            })
            keep_uids.append(asset.uid)

            if root_uid:
                edges.append({"from": root_uid, "to": asset.uid, "label": "smart form"})

            sx += 360
            if sx > 1450:
                sx = 120
                sy += 250

        GRAPH_PATH.write_text(json.dumps({"nodes": nodes, "edges": edges}, indent=2))

        stale = FormFieldMapping.objects.exclude(asset_uid__in=keep_uids)
        stale_count = stale.count()
        stale.delete()

        for uid in keep_uids:
            FormFieldMapping.objects.update_or_create(
                asset_uid=uid,
                defaults={
                    "name_field": "full_name",
                    "phone_field": "phone",
                    "age_field": "age",
                    "dob_field": "date_of_birth",
                    "village_field": "village",
                    "auto_create_person": True,
                },
            )

        call_command("refresh_people_lookup_csv")
        call_command("auto_sync_person_registry")

        self.stdout.write("CLEAN PRODUCTION GRAPH COMPLETE")
        self.stdout.write(f"Nodes kept: {len(nodes)}")
        self.stdout.write(f"Edges kept: {len(edges)}")
        self.stdout.write(f"Mappings removed: {stale_count}")
        self.stdout.write("Kept UIDs:")
        for uid in keep_uids:
            self.stdout.write(f"  {uid}")
