class CommandCenterButtonMiddleware:
    """
    Safe version:
    - Only injects on normal Kobo HTML pages
    - Only after user is authenticated
    - Skips login, API, static, media, admin
    - Skips compressed/streaming responses
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        try:
            if not getattr(request, "user", None) or not request.user.is_authenticated:
                return response

            if getattr(response, "streaming", False):
                return response

            if response.status_code != 200:
                return response

            path = request.path or ""

            skip_prefixes = [
                "/accounts/login",
                "/accounts/signup",
                "/api/",
                "/static/",
                "/media/",
                "/admin/",
                "/jsi18n/",
            ]

            if any(path.startswith(p) for p in skip_prefixes):
                return response

            content_type = response.get("Content-Type", "")
            if "text/html" not in content_type:
                return response

            if response.get("Content-Encoding"):
                return response

            charset = getattr(response, "charset", "utf-8") or "utf-8"
            html = response.content.decode(charset, errors="ignore")

            if "person-registry-command-center-safe-button" in html:
                return response

            if "</body>" not in html.lower():
                return response

            snippet = """
<style>
.person-registry-command-center-safe-button {
    position: fixed;
    right: 22px;
    bottom: 22px;
    z-index: 999999;
    display: inline-flex;
    align-items: center;
    gap: 9px;
    padding: 14px 19px;
    border-radius: 999px;
    text-decoration: none !important;
    font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif;
    font-size: 14px;
    font-weight: 950;
    letter-spacing: -0.02em;
    color: #111827 !important;
    background: linear-gradient(135deg, rgba(246,196,83,.98), rgba(56,189,248,.92));
    border: 1px solid rgba(255,255,255,.64);
    box-shadow: 0 22px 60px rgba(0,0,0,.30);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    transition: transform .16s ease, box-shadow .16s ease, filter .16s ease;
}
.person-registry-command-center-safe-button:hover {
    transform: translateY(-3px) scale(1.015);
    box-shadow: 0 28px 70px rgba(0,0,0,.38);
    filter: saturate(1.12);
}
.person-registry-command-center-safe-button span {
    display: inline-block;
    width: 24px;
    height: 24px;
    border-radius: 999px;
    background: rgba(17,24,39,.14);
    text-align: center;
    line-height: 24px;
}
@media (max-width: 640px) {
    .person-registry-command-center-safe-button {
        right: 12px;
        bottom: 12px;
        padding: 12px 14px;
        font-size: 13px;
    }
}
</style>
<a class="person-registry-command-center-safe-button" href="/api/v2/person-registry/home/">
    <span>⚡</span> Command Center
</a>
"""

            lower = html.lower()
            pos = lower.rfind("</body>")
            html = html[:pos] + snippet + html[pos:]

            response.content = html.encode(charset)
            if response.has_header("Content-Length"):
                response["Content-Length"] = str(len(response.content))

        except Exception:
            return response

        return response
