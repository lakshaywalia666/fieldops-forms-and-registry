
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Check Enterprise Governance Pack"

    def handle(self, *args, **options):
        from kobo.apps.person_registry.models import (
            OrganizationUnit, UserOrgRole, FormOrgAssignment, Notification,
            BulkActionLog, DataRetentionPolicy, SystemTestRun, Person
        )

        self.stdout.write("ENTERPRISE GOVERNANCE DOCTOR")
        self.stdout.write("============================")
        self.stdout.write(f"Organization units: {OrganizationUnit.objects.count()}")
        self.stdout.write(f"User role assignments: {UserOrgRole.objects.count()}")
        self.stdout.write(f"Form assignments: {FormOrgAssignment.objects.count()}")
        self.stdout.write(f"Notifications: {Notification.objects.count()}")
        self.stdout.write(f"Bulk action logs: {BulkActionLog.objects.count()}")
        self.stdout.write(f"Data policies: {DataRetentionPolicy.objects.count()}")
        self.stdout.write(f"System test runs: {SystemTestRun.objects.count()}")

        has_org_field = hasattr(Person, "org_unit")
        self.stdout.write(f"Person org_unit field: {has_org_field}")

        self.stdout.write("OK Enterprise governance models loaded")
