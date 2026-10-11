
import json
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand

from kpi.models.asset import Asset
from kobo.apps.openrosa.apps.logger.models import XForm
from kobo.apps.person_registry.models import FormFieldMapping


GRAPH_PATH = Path("/srv/src/kpi/kobo/apps/person_registry/generated/form_graph.json")


def default_graph():
    nodes = []
    edges = []

    preferred = [
        "Final Person Registration",
        "Final Follow Up",
        "Final Lab Report",
        "Final Consent",
        "Final Assessment",
    ]

    x = 80
    y = 90
    last_uid = None

    for name in preferred:
        asset = Asset.objects.filter(
            name=name,
            asset_type="survey",
            owner__username="super_admin",
        ).order_by("-date_created").first()

        if not asset:
            continue

        xform = XForm.objects.filter(id_string=asset.uid).first()
        if not xform:
            continue

        nodes.append({
            "uid": asset.uid,
            "name": asset.name,
            "x": x,
            "y": y,
            "type": "production",
        })

        if last_uid:
            edges.append({
                "from": last_uid,
                "to": asset.uid,
                "label": "related",
            })

        last_uid = asset.uid
        x += 240

    smart_assets = Asset.objects.filter(
        asset_type="survey",
        name__istartswith="Smart",
    ).order_by("-date_created")[:8]

    sx = 120
    sy = 320

    for asset in smart_assets:
        xform = XForm.objects.filter(id_string=asset.uid).first()
        if not xform:
            continue

        nodes.append({
            "uid": asset.uid,
            "name": asset.name,
            "x": sx,
            "y": sy,
            "type": "smart",
        })

        if nodes:
            edges.append({
                "from": nodes[0]["uid"],
                "to": asset.uid,
                "label": "custom",
            })

        sx += 240
        if sx > 900:
            sx = 120
            sy += 180

    return {"nodes": nodes, "edges": edges}


class Command(BaseCommand):
    help = "Build/apply form relationship graph and register graph forms into person-link infrastructure"

    def add_arguments(self, parser):
        parser.add_argument("--build-default", action="store_true")
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        GRAPH_PATH.parent.mkdir(parents=True, exist_ok=True)

        if options["build_default"] or not GRAPH_PATH.exists():
            data = default_graph()
            GRAPH_PATH.write_text(json.dumps(data, indent=2))
            self.stdout.write(f"Default graph written: {GRAPH_PATH}")
        else:
            data = json.loads(GRAPH_PATH.read_text() or "{}")

        nodes = data.get("nodes", [])
        registered = 0

        if options["apply"]:
            for node in nodes:
                uid = node.get("uid")
                if not uid:
                    continue

                xform = XForm.objects.filter(id_string=uid).first()
                if not xform:
                    self.stdout.write(f"SKIP no XForm: {uid}")
                    continue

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
                registered += 1

            call_command("refresh_people_lookup_csv")
            call_command("auto_sync_person_registry")
            self.stdout.write(f"Graph forms registered/applied: {registered}")

        self.stdout.write(f"Nodes: {len(nodes)}")
        self.stdout.write(f"Edges: {len(data.get('edges', []))}")
