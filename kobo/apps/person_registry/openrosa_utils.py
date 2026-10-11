import requests
from django.conf import settings
from urllib.parse import urlparse, urlunparse


def _portable_public_enketo_url():
    public_url = settings.ENKETO_URL.rstrip('/')
    internal_url = getattr(settings, 'ENKETO_INTERNAL_URL', None)
    parsed = urlparse(public_url)
    if (
        internal_url
        and parsed.scheme == 'http'
        and parsed.hostname
        and parsed.port is None
        and parsed.hostname.endswith('.nip.io')
    ):
        parsed = parsed._replace(netloc=f'{parsed.hostname}:8080')
        public_url = urlunparse(parsed).rstrip('/')
    return public_url


# separated out for easier mocking/testing
def create_enketo_links(data):
    enketo_url = getattr(settings, 'ENKETO_INTERNAL_URL', None) or settings.ENKETO_URL
    public_url = _portable_public_enketo_url()
    public_url_parts = urlparse(public_url)
    headers = {}
    if enketo_url.rstrip('/') != settings.ENKETO_URL.rstrip('/'):
        headers = {
            'Host': public_url_parts.netloc,
            'X-Forwarded-Host': public_url_parts.netloc,
            'X-Forwarded-Proto': public_url_parts.scheme,
        }
    return requests.post(
        f'{enketo_url.rstrip("/")}/{settings.ENKETO_SURVEY_ENDPOINT}',
        # bare tuple implies basic auth
        auth=(settings.ENKETO_API_KEY, ''),
        data=data,
        headers=headers,
    )
