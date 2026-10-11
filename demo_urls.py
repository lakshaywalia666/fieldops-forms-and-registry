from django.urls import include, path
from django.http import HttpResponseRedirect, HttpResponseNotFound
import os
from django.views.static import serve
from django.contrib.auth import login, get_user_model
from django.conf import settings
import kobo.urls
def entry(request):
    if os.environ.get('PORTFOLIO_DEMO') != '1': return HttpResponseNotFound()
    user = get_user_model().objects.get(username="portfolio_demo")
    login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
    return HttpResponseRedirect("/api/v2/person-registry/command-center/")
urlpatterns = [path('static/<path:path>', serve, {'document_root': settings.STATIC_ROOT}), path("demo/", entry), path("api/v2/person-registry/", include("kobo.apps.person_registry.urls"))] + kobo.urls.urlpatterns
