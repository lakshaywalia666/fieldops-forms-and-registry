
import json
from pathlib import Path

from django.core.management.base import BaseCommand
from kpi.models.asset import Asset
from kobo.apps.openrosa.apps.logger.models import XForm
from kobo.apps.openrosa.apps.viewer.models.parsed_instance import ParsedInstance
from kobo.apps.person_registry.models import FormFieldMapping


GRAPH_PATH = Path("/srv/src/kpi/kobo/apps/person_registry/generated/form_graph.json")


def row_names(asset):
    names = set()
    for row in (asset.content or {}).get("survey", []):
        name = row.get("name")
        if name:
            names.add(name)
    return names


def asset_health(asset):
    xform = XForm.objects.filter(id_string=asset.uid).first()
    mapped = FormFieldMapping.objects.filter(asset_uid=asset.uid).first()
    names = row_names(asset)
    submissions = ParsedInstance.objects.filter(instance__xform=xform).count() if xform else 0

    has_person_code = "person_code" in names
    has_full_name = "full_name" in names or "new_full_name" in names
    has_phone = "phone" in names or "new_phone" in names
    has_dob = "date_of_birth" in names or "new_date_of_birth" in names
    has_village = "village" in names or "new_village" in names
    has_link_key = "person_link_key" in names

    warnings = []
    if not xform:
        warnings.append("not_deployed")
    if not mapped:
        warnings.append("not_registered")
    if not (has_person_code or has_full_name):
        warnings.append("missing_identity")
    if mapped and not xform:
        warnings.append("registered_but_not_deployed")
    if not has_link_key:
        warnings.append("missing_person_link_key")

    score = 100
    score -= 25 if not xform else 0
    score -= 20 if not mapped else 0
    score -= 25 if not (has_person_code or has_full_name) else 0
    score -= 10 if not has_link_key else 0
    score = max(0, score)

    return {
        "uid": asset.uid,
        "name": asset.name,
        "deployed": bool(xform),
        "mapped": bool(mapped),
        "submissions": submissions,
        "has_person_code": has_person_code,
        "has_full_name": has_full_name,
        "has_phone": has_phone,
        "has_dob": has_dob,
        "has_village": has_village,
        "has_link_key": has_link_key,
        "warnings": warnings,
        "score": score,
    }


class Command(BaseCommand):
    help = "Print form graph production health"

    def handle(self, *args, **options):
        graph = {"nodes": [], "edges": []}
        if GRAPH_PATH.exists():
            try:
                graph = json.loads(GRAPH_PATH.read_text() or "{}")
            except Exception:
                pass

        self.stdout.write("FORM GRAPH HEALTH")
        self.stdout.write("=================")
        self.stdout.write(f"Nodes: {len(graph.get('nodes', []))}")
        self.stdout.write(f"Edges: {len(graph.get('edges', []))}")

        for node in graph.get("nodes", []):
            uid = node.get("uid")
            asset = Asset.objects.filter(uid=uid).first()
            if not asset:
                self.stdout.write(f"BAD missing asset: {uid}")
                continue

            h = asset_health(asset)
            status = "OK" if h["score"] >= 80 else "WARN" if h["score"] >= 50 else "BAD"
            self.stdout.write(f"{status} {h['score']:3} {asset.name} {asset.uid} warnings={h['warnings']}")
