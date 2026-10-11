from django.core.management.base import BaseCommand

from kobo.apps.openrosa.apps.logger.models import XForm
from kobo.apps.openrosa.apps.viewer.models.parsed_instance import ParsedInstance
from kobo.apps.person_registry.models import (
    Person,
    FormFieldMapping,
    LinkedSubmission,
    generate_person_code,
)


def clean(value):
    return str(value or "").strip()


class Command(BaseCommand):
    help = "Link existing Kobo form submissions to Person Registry"

    def add_arguments(self, parser):
        parser.add_argument("asset_uid")
        parser.add_argument("--name-field", required=True)
        parser.add_argument("--phone-field", default="")
        parser.add_argument("--age-field", default="")
        parser.add_argument("--dob-field", default="")
        parser.add_argument("--village-field", default="")
        parser.add_argument("--auto-create", action="store_true")

    def handle(self, *args, **options):
        asset_uid = options["asset_uid"]

        mapping, _ = FormFieldMapping.objects.update_or_create(
            asset_uid=asset_uid,
            defaults={
                "name_field": options["name_field"],
                "phone_field": options["phone_field"],
                "age_field": options["age_field"],
                "dob_field": options["dob_field"],
                "village_field": options["village_field"],
                "auto_create_person": options["auto_create"],
            },
        )

        xform = XForm.objects.get(id_string=asset_uid)
        submissions = ParsedInstance.objects.filter(instance__xform=xform).order_by("id")

        created_people = 0
        matched_people = 0
        created_links = 0
        existing_links = 0
        skipped = 0

        for parsed in submissions:
            data = parsed.to_dict()

            name = clean(data.get(mapping.name_field))
            phone = clean(data.get(mapping.phone_field)) if mapping.phone_field else ""
            age = clean(data.get(mapping.age_field)) if mapping.age_field else ""
            dob = clean(data.get(mapping.dob_field)) if mapping.dob_field else ""
            village = clean(data.get(mapping.village_field)) if mapping.village_field else ""

            person = None
            reason = "no_match"

            if phone:
                person = Person.objects.filter(phone=phone).first()
                if person:
                    reason = "phone_exact_match"

            if person is None and name and village and dob:
                person = Person.objects.filter(
                    full_name__iexact=name,
                    village__iexact=village,
                    date_of_birth=dob,
                ).first()
                if person:
                    reason = "name_dob_village_match"

            if person is None and name and village:
                person = Person.objects.filter(
                    full_name__iexact=name,
                    village__iexact=village,
                ).first()
                if person:
                    reason = "name_village_match"

            if person is None:
                if not mapping.auto_create_person:
                    skipped += 1
                    continue

                person = Person.objects.create(
                    person_code=generate_person_code(
                        first_name=name,
                        date_of_birth=dob,
                        village=village,
                    ),
                    full_name=name,
                    phone=phone,
                    age=age,
                    date_of_birth=dob,
                    village=village,
                )
                created_people += 1
                reason = "created_new_person"
            else:
                matched_people += 1

            link, created = LinkedSubmission.objects.get_or_create(
                asset_uid=asset_uid,
                submission_id=str(parsed.instance_id),
                defaults={
                    "person": person,
                    "submission_uuid": str(parsed.instance.uuid),
                    "form_name": xform.title,
                    "link_status": "linked",
                    "link_confidence": 1.0,
                    "link_reason": reason,
                },
            )

            if created:
                created_links += 1
            else:
                existing_links += 1

        self.stdout.write("AUTO LINK COMPLETE")
        self.stdout.write(f"Asset UID: {asset_uid}")
        self.stdout.write(f"Form title: {xform.title}")
        self.stdout.write(f"Submissions processed: {submissions.count()}")
        self.stdout.write(f"Created people: {created_people}")
        self.stdout.write(f"Matched people: {matched_people}")
        self.stdout.write(f"Created links: {created_links}")
        self.stdout.write(f"Existing links: {existing_links}")
        self.stdout.write(f"Skipped: {skipped}")
