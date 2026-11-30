"""Exact legacy ML routes; no general proxy or independent business writes."""
import re
import secrets

PREFIX = "/ml-compat"
LEGACY_HOST = "ml-sync.zeabur.app"
TARGET_BASE = "https://n8n.ops.funlab.net/ml-compat"
MAX_BODY = 20 * 1024 * 1024
ROUTES = {
    "/oauth/start": {"GET"},
    "/oauth/apps-page": {"GET"},
    "/oauth/callback": {"GET"},
    "/webhook/ml": {"POST"},
    "/report/ml-close/audit": {"POST"},
    "/report/ml-close/recalc-cost": {"POST"},
    "/report/ml-close/card": {"GET", "POST"},
    "/report/ml-close/status": {"GET", "POST"},
    "/report/ml-close/confirm": {"POST"},
    "/report/sync-feishu-monthly": {"POST"},
    "/procurement/ml-stock": {"GET"},
    "/report/ml-intake/test/upload": {"GET"},
    "/report/ml-intake/test/portal.js": {"GET"},
    "/report/ml-intake/test/status": {"GET"},
    "/report/ml-intake/test/files": {"POST"},
}
HOP_HEADERS = {b"host", b"connection", b"keep-alive", b"proxy-authenticate",
               b"proxy-authorization", b"te", b"trailer", b"transfer-encoding",
               b"upgrade", b"content-length", b"x-ml-compat-key",
               b"x-forwarded-host", b"x-forwarded-for", b"x-forwarded-proto"}


def allowed(path, method):
    if any(c in path for c in ("%", "\\", "//")) or "/../" in path:
        return False
    methods = ROUTES.get(path, set())
    if re.fullmatch(r"/report/ml-intake/test/files/[a-f0-9]{32}", path):
        methods = {"GET"}
    return method in methods


def forwarded_headers(headers, old_token, new_token):
    result = []
    for key, value in headers:
        key = key.lower()
        if key in HOP_HEADERS:
            continue
        if key == b"authorization" and old_token and secrets.compare_digest(
                value, b"Bearer " + old_token.encode()):
            value = b"Bearer " + new_token.encode()
        result.append((key, value))
    result.append((b"x-ml-compat-key", new_token.encode()))
    return result


async def reject(send, status):
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"text/plain"),
                            (b"cache-control", b"no-store")]})
    await send({"type": "http.response.body", "body": b"ML compatibility request rejected"})


class TargetGate:
    def __init__(self, core, key, ready=lambda: True):
        if not key:
            raise ValueError("SERVICE_AUTH_TOKEN required")
        self.core, self.key, self.ready = core, key.encode(), ready

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.core(scope, receive, send)
        path = scope["path"]
        if path != PREFIX and not path.startswith(PREFIX + "/"):
            return await self.core(scope, receive, send)
        keys = [v for k, v in scope["headers"] if k.lower() == b"x-ml-compat-key"]
        if len(keys) != 1 or not secrets.compare_digest(keys[0], self.key):
            return await reject(send, 401)
        original = path[len(PREFIX):]
        if not allowed(original, scope["method"]):
            return await reject(send, 404)
        if not self.ready():
            return await reject(send, 503)
        child = dict(scope, path=original, raw_path=original.encode(), scheme="https")
        child["headers"] = [(k, v) for k, v in scope["headers"]
                            if k.lower() not in {b"host", b"x-ml-compat-key"}]
        child["headers"].append((b"host", LEGACY_HOST.encode()))
        return await self.core(child, receive, send)
