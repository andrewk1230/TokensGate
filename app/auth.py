"""Optional bearer-token authentication for the gateway.

The gateway fronts a *paid* upstream API, so an unauthenticated deployment is
an open relay for someone else's API credits. Set ``GATEWAY_API_KEYS`` (comma
separated) to require a matching ``Authorization: Bearer <key>`` on protected
routes.

When ``GATEWAY_API_KEYS`` is empty, auth is DISABLED and every request passes —
this preserves the zero-config local-dev experience and the test suite. Any
production deployment MUST configure keys.

Keys are compared with ``hmac.compare_digest`` to avoid leaking length/contents
through timing side channels.
"""

from __future__ import annotations

import hmac

from fastapi import Header, HTTPException

from app.config import GATEWAY_API_KEYS


def _extract_bearer(authorization: str) -> str:
    prefix = "bearer "
    if not authorization.lower().startswith(prefix):
        return ""
    return authorization[len(prefix):].strip()


def require_api_key(authorization: str = Header(default="")) -> None:
    """FastAPI dependency. No-op when auth is disabled; 401 on bad key.

    Returns ``None`` so handlers don't accidentally treat the dependency value
    as a usable client identity (use ``client_id_from_request`` for that).
    """
    if not GATEWAY_API_KEYS:
        return  # auth disabled

    token = _extract_bearer(authorization)
    if not token:
        raise HTTPException(
            status_code=401,
            detail="Missing or malformed Authorization bearer token",
        )
    # Constant-time compare against every configured key.
    if not any(hmac.compare_digest(token, key) for key in GATEWAY_API_KEYS):
        raise HTTPException(status_code=401, detail="Invalid API key")
