from django.apps import AppConfig
from django.db.models.signals import post_save

def sync_instance_to_registry(sender, instance, created, **kwargs):
    from kobo.apps.person_registry.auto_engine import process_submission
    from kobo.apps.person_registry.management.commands.refresh_people_lookup_csv import Command
    try:
        # Process the submission and map it to a Person
        process_submission(instance)
        
        # Refresh the lookup CSV silently in background
        cmd = Command()
        cmd.handle()
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Auto-sync failed: {e}")

class PersonRegistryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "kobo.apps.person_registry"
    verbose_name = "Person Registry"

    def ready(self):
        from kobo.apps.openrosa.apps.logger.models import Instance
        post_save.connect(sync_instance_to_registry, sender=Instance)

