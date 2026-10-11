
import csv
import hashlib
from pathlib import Path

from django.apps import apps
from django.core.files import File
from django.core.management.base import BaseCommand

from kobo.apps.openrosa.apps.logger.models import XForm
from kobo.apps.person_registry.models import Person, FormFieldMapping


def find_metadata_model():
    for model in apps.get_models():
        if model.__name__ == "MetaData":
            field_names = {f.name for f in model._meta.fields}
            if "xform" in field_names:
                return model
    return None


def file_hash(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class Command(BaseCommand):
    help = "Generate people_lookup.csv and attach it to active registered person-linked forms"

    def add_arguments(self, parser):
        parser.add_argument("--no-attach", action="store_true")

    def handle(self, *args, **options):
        out_dir = Path("/srv/src/kpi/kobo/apps/person_registry/generated")
        out_dir.mkdir(parents=True, exist_ok=True)

        csv_path = out_dir / "people_lookup.csv"

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "person_code",
                "full_name",
                "phone",
                "date_of_birth",
                "age",
                "village",
            ])

            for p in Person.objects.all().order_by("person_code"):
                writer.writerow([
                    p.person_code or "",
                    p.full_name or "",
                    p.phone or "",
                    p.date_of_birth or "",
                    p.age or "",
                    p.village or "",
                ])

        self.stdout.write(f"CSV generated: {csv_path}")
        self.stdout.write(f"People exported: {Person.objects.count()}")

        if options["no_attach"]:
            return

        MetaData = find_metadata_model()
        if not MetaData:
            self.stdout.write("WARN: Could not find MetaData model. CSV generated but not attached.")
            return

        fields = {f.name for f in MetaData._meta.fields}
        active_uids = list(FormFieldMapping.objects.values_list("asset_uid", flat=True))

        attached = 0

        for asset_uid in sorted(active_uids):
            xform = XForm.objects.filter(id_string=asset_uid).first()
            if not xform:
                self.stdout.write(f"SKIP no XForm for uid={asset_uid}")
                continue

            qs = MetaData.objects.filter(xform=xform)

            if "data_value" in fields:
                qs.filter(data_value="people_lookup.csv").delete()
            elif "data_file" in fields:
                qs.filter(data_file__icontains="people_lookup.csv").delete()

            obj_kwargs = {"xform": xform}

            if "data_type" in fields:
                obj_kwargs["data_type"] = "media"

            if "data_value" in fields:
                obj_kwargs["data_value"] = "people_lookup.csv"

            if "file_hash" in fields:
                obj_kwargs["file_hash"] = file_hash(csv_path)

            obj = MetaData(**obj_kwargs)

            if "data_file" in fields:
                with open(csv_path, "rb") as fh:
                    obj.data_file.save("people_lookup.csv", File(fh), save=False)

            obj.save()
            attached += 1
            self.stdout.write(f"Attached people_lookup.csv to {xform.title} {xform.id_string}")

        self.stdout.write(f"DONE attached={attached}")
