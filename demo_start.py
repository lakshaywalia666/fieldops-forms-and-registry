import os, django, subprocess, time
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "demo_settings")
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from kobo.apps.person_registry.models import Person
call_command("migrate", interactive=False)
user, created = get_user_model().objects.get_or_create(username="portfolio_demo", defaults={"is_staff":True,"is_superuser":True,"email":"demo@example.invalid"})
if created:
    user.set_password(os.environ["FIELDOPS_DEMO_PASSWORD"]); user.save()
for index, name in enumerate(["Demo Resident One", "Demo Resident Two", "Demo Resident Three"],1):
    Person.objects.get_or_create(person_code=f"DEMO-{index:03d}", defaults={"full_name":name,"village":"Demo Village","created_by":user})
call_command("runserver", "0.0.0.0:8000", use_reloader=False)
