from django.core.management.base import BaseCommand

from kobo.apps.person_registry.auto_engine import sync_all_forms


class Command(BaseCommand):
    help = "Automatically sync all Kobo submissions into the Person Registry"

    def add_arguments(self, parser):
        parser.add_argument("--limit-forms", type=int, default=0)
        parser.add_argument("--limit-submissions", type=int, default=0)

    def handle(self, *args, **options):
        limit_forms = options.get("limit_forms") or None
        limit_submissions = options.get("limit_submissions") or None

        stats = sync_all_forms(
            limit_forms=limit_forms,
            limit_submissions=limit_submissions,
            stdout=self.stdout,
        )

        self.stdout.write("AUTO PERSON REGISTRY SYNC COMPLETE")
        self.stdout.write(f"Forms seen: {stats['forms_seen']}")
        self.stdout.write(f"Submissions seen: {stats['submissions_seen']}")
        self.stdout.write(f"Linked/new matches: {stats['linked_or_existing']}")
        self.stdout.write(f"Already linked: {stats['already_linked']}")
        self.stdout.write(f"Auto-created people: {stats['auto_created']}")
        self.stdout.write(f"Skipped: {stats['skipped']}")
        self.stdout.write(f"Errors: {stats['errors']}")
        self.stdout.write(f"Reasons: {stats['reasons']}")
