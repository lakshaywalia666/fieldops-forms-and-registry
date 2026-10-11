
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Show person registry analytics summary"

    def handle(self, *args, **options):
        from kobo.apps.person_registry.models import Person, LinkedSubmission, FormFieldMapping
        from kobo.apps.openrosa.apps.logger.models import XForm
        from kobo.apps.openrosa.apps.viewer.models.parsed_instance import ParsedInstance

        self.stdout.write("PERSON REGISTRY ANALYTICS")
        self.stdout.write("=========================")
        self.stdout.write(f"People: {Person.objects.count()}")
        self.stdout.write(f"Linked submissions: {LinkedSubmission.objects.count()}")
        self.stdout.write(f"Total parsed submissions: {ParsedInstance.objects.count()}")
        self.stdout.write(f"Deployed XForms: {XForm.objects.count()}")
        self.stdout.write(f"Field mappings: {FormFieldMapping.objects.count()}")
        self.stdout.write("")

        self.stdout.write("By form:")
        for form_name in LinkedSubmission.objects.values_list("form_name", flat=True).distinct():
            self.stdout.write(f"- {form_name}: {LinkedSubmission.objects.filter(form_name=form_name).count()}")

        self.stdout.write("")
        self.stdout.write("By reason:")
        for reason in LinkedSubmission.objects.values_list("link_reason", flat=True).distinct():
            self.stdout.write(f"- {reason}: {LinkedSubmission.objects.filter(link_reason=reason).count()}")
