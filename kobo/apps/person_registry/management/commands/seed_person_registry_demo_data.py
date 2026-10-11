
import random
import uuid
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from kobo.apps.person_registry.models import Person, LinkedSubmission, FormFieldMapping


DEMO_FORMS = [
    ("DEMO_FORM_01_REGISTRATION", "Demo Registration Form"),
    ("DEMO_FORM_02_FOLLOW_UP", "Demo Follow Up Form"),
    ("DEMO_FORM_03_LAB_REPORT", "Demo Lab Report Form"),
    ("DEMO_FORM_04_CONSENT", "Demo Consent Form"),
    ("DEMO_FORM_05_ASSESSMENT", "Demo Assessment Form"),
]

FIRST_NAMES = [
    "Amit", "Sunita", "Ravi", "Priya", "Kiran", "Meena", "Sanjay", "Pooja",
    "Rahul", "Neha", "Vikram", "Anita", "Deepak", "Ritu", "Arjun", "Kavita",
    "Mohit", "Seema", "Nitin", "Geeta"
]

LAST_NAMES = [
    "Kumar", "Devi", "Singh", "Sharma", "Verma", "Yadav", "Gupta", "Walia",
    "Thakur", "Chauhan", "Malik", "Rana", "Saini", "Mehta", "Bisht"
]

VILLAGES = [
    "TestVillage", "Rampur", "Shivpur", "Lakshmi Nagar", "Green Colony",
    "Model Town", "Ashok Vihar", "New Basti", "Sector 12", "Old Market"
]

REASONS = [
    ("auto_created_person", 0.70),
    ("person_code_exact", 1.00),
    ("phone_exact", 0.95),
    ("name_dob_village_exact", 0.90),
    ("name_village_single_match", 0.75),
]


class Command(BaseCommand):
    help = "Seed safe demo people and linked submissions for analytics testing"

    def add_arguments(self, parser):
        parser.add_argument("--people", type=int, default=1000)
        parser.add_argument("--clear-demo", action="store_true")
        parser.add_argument("--seed", type=int, default=42)

    def clear_demo(self):
        deleted_links, _ = LinkedSubmission.objects.filter(asset_uid__startswith="DEMO_FORM_").delete()
        deleted_people, _ = Person.objects.filter(person_code__startswith="P-DEMO-").delete()
        deleted_maps, _ = FormFieldMapping.objects.filter(asset_uid__startswith="DEMO_FORM_").delete()

        self.stdout.write(f"Cleared demo links: {deleted_links}")
        self.stdout.write(f"Cleared demo people: {deleted_people}")
        self.stdout.write(f"Cleared demo mappings: {deleted_maps}")

    def handle(self, *args, **options):
        random.seed(options["seed"])

        if options["clear_demo"]:
            self.clear_demo()

        total_people = options["people"]
        today = timezone.now()

        for asset_uid, form_name in DEMO_FORMS:
            FormFieldMapping.objects.get_or_create(
                asset_uid=asset_uid,
                defaults={
                    "name_field": "full_name",
                    "phone_field": "phone",
                    "age_field": "age",
                    "dob_field": "date_of_birth",
                    "village_field": "village",
                    "auto_create_person": True,
                },
            )

        created_people = 0
        created_links = 0

        for i in range(1, total_people + 1):
            first = FIRST_NAMES[(i - 1) % len(FIRST_NAMES)]
            last = LAST_NAMES[(i * 7) % len(LAST_NAMES)]
            village = VILLAGES[(i * 3) % len(VILLAGES)]
            age = 18 + (i % 55)
            dob_year = date.today().year - age
            dob = date(dob_year, ((i % 12) + 1), ((i % 27) + 1)).isoformat()

            person_code = f"P-DEMO-{i:06d}"
            phone = f"98{i:08d}"[-10:]

            person, was_created = Person.objects.get_or_create(
                person_code=person_code,
                defaults={
                    "full_name": f"{first} {last}",
                    "phone": phone,
                    "age": str(age),
                    "date_of_birth": dob,
                    "village": village,
                },
            )

            if was_created:
                created_people += 1

            form_index = (i - 1) % len(DEMO_FORMS)
            asset_uid, form_name = DEMO_FORMS[form_index]

            reason, confidence = REASONS[i % len(REASONS)]
            submission_id = (form_index + 1) * 1000000 + i

            link, was_link_created = LinkedSubmission.objects.get_or_create(
                asset_uid=asset_uid,
                submission_id=submission_id,
                defaults={
                    "person": person,
                    "submission_uuid": str(uuid.uuid4()),
                    "form_name": form_name,
                    "link_status": "linked",
                    "link_confidence": confidence,
                    "link_reason": reason,
                },
            )

            if was_link_created:
                created_links += 1
                days_ago = i % 30
                link.linked_at = today - timedelta(days=days_ago)
                link.save(update_fields=["linked_at"])

        self.stdout.write("DEMO DATA READY")
        self.stdout.write(f"People requested: {total_people}")
        self.stdout.write(f"Demo people created now: {created_people}")
        self.stdout.write(f"Demo links created now: {created_links}")
        self.stdout.write(f"Demo forms: {len(DEMO_FORMS)}")
        self.stdout.write("Use --clear-demo to remove demo data later.")
