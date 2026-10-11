
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Check Production Operations Pack"

    def handle(self, *args, **options):
        from kobo.apps.person_registry.models import (
            Person, LinkedSubmission, FormFieldMapping,
            AuditLog, DataReviewItem, WorkflowTask, PersonNote, PersonMergeHistory
        )

        self.stdout.write("PRODUCTION OPS DOCTOR")
        self.stdout.write("=====================")
        self.stdout.write(f"People: {Person.objects.count()}")
        self.stdout.write(f"Linked submissions: {LinkedSubmission.objects.count()}")
        self.stdout.write(f"Field mappings: {FormFieldMapping.objects.count()}")
        self.stdout.write(f"Review items: {DataReviewItem.objects.count()}")
        self.stdout.write(f"Open tasks: {WorkflowTask.objects.filter(status='open').count()}")
        self.stdout.write(f"Audit logs: {AuditLog.objects.count()}")
        self.stdout.write(f"Notes: {PersonNote.objects.count()}")
        self.stdout.write(f"Merge records: {PersonMergeHistory.objects.count()}")
        self.stdout.write("OK Production operations models loaded")
