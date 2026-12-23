"""Who is signed in.

The app does not handle passwords. In production it sits behind a sign-in
gateway (Google IAP, Cloudflare Access or similar) that only lets databeat.io
Google accounts through and passes the signed-in email in a request header.
The hosting choice is made in Step 4; this module reads the header that
gateway sends.

AUTH_MODE=dev    local development: everyone is DEV_USER (default dev@databeat.io)
AUTH_MODE=proxy  production (the default): email read from the gateway's header
"""
import os

from fastapi import HTTPException, Request

ALLOWED_DOMAIN = os.environ.get("ALLOWED_DOMAIN", "databeat.io")

# Headers set by common sign-in gateways, checked in order.
EMAIL_HEADERS = [
    "x-goog-authenticated-user-email",       # Google Cloud IAP ("accounts.google.com:name@domain")
    "cf-access-authenticated-user-email",    # Cloudflare Access
    "x-forwarded-email",                     # oauth2-proxy and similar
]


def current_user(request: Request) -> str:
    if os.environ.get("AUTH_MODE", "proxy") == "dev":
        return os.environ.get("DEV_USER", f"dev@{ALLOWED_DOMAIN}")
    for header in EMAIL_HEADERS:
        value = request.headers.get(header)
        if value:
            email = value.split(":")[-1].strip().lower()
            if email.endswith("@" + ALLOWED_DOMAIN):
                return email
            raise HTTPException(status_code=403, detail=f"Only @{ALLOWED_DOMAIN} accounts can use this platform.")
    raise HTTPException(status_code=401, detail="Not signed in.")
