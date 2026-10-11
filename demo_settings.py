from kobo.settings.base import *
import os
SECRET_KEY = os.environ["FIELDOPS_SECRET_KEY"]
DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "fieldops-form-platform"]
CSRF_TRUSTED_ORIGINS = ["http://127.0.0.1:9035", "http://localhost:9035"]
INSTALLED_APPS = list(INSTALLED_APPS) + ["kobo.apps.person_registry.apps.PersonRegistryConfig"]
ROOT_URLCONF = "demo_urls"
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# The isolated portfolio demonstration uses KoboToolbox's supported single-DB router.
DATABASE_ROUTERS = ["kpi.db_routers.SingleDatabaseRouter"]
DATABASES["kobocat"] = DATABASES["default"]

OPENROSA_DB_ALIAS = 'default'

if os.environ.get('PORTFOLIO_DEMO') == '1':
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False
