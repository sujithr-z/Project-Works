# backend/api/deps.py

import base64
import binascii
import hashlib
import hmac
import json
from collections.abc import Generator
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.config.settings import settings
from backend.database.session import SessionLocal

DEVELOPMENT_FARMER_ID = UUID("00000000-0000-0000-0000-000000000001")
DEVELOPMENT_EXPERT_ID = UUID("00000000-0000-0000-0000-0000000000ff")
DEVELOPMENT_DASHBOARD_USER_ID = UUID("00000000-0000-0000-0000-000000000001")

_bearer = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    """Provide a request-scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def decode_access_token(token: str) -> dict[str, Any]:
    """Verify and decode the compact HMAC JWT issued by the auth router."""
    try:
        encoded_header, encoded_payload, encoded_signature = token.split(".")
        signing_input = f"{encoded_header}.{encoded_payload}".encode()
        expected = hmac.new(
            settings.SECRET_KEY.encode(), signing_input, hashlib.sha256
        ).digest()
        if not hmac.compare_digest(expected, _b64decode(encoded_signature)):
            raise ValueError("invalid signature")
        header = json.loads(_b64decode(encoded_header))
        payload = json.loads(_b64decode(encoded_payload))
        if header.get("alg") != "HS256" or payload.get("typ") != "access":
            raise ValueError("invalid token metadata")
        if int(payload.get("exp", 0)) <= int(datetime.now(timezone.utc).timestamp()):
            raise ValueError("token expired")
        UUID(str(payload["sub"]))
        return payload
    except (
        ValueError,
        KeyError,
        TypeError,
        json.JSONDecodeError,
        UnicodeDecodeError,
        binascii.Error,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def _identity_from_credentials(
    credentials: HTTPAuthorizationCredentials | None,
    allowed_roles: set[str],
    development_identity: UUID,
    role_name: str,
) -> UUID:
    if credentials:
        payload = decode_access_token(credentials.credentials)
        if payload.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"{role_name} role required",
            )
        return UUID(str(payload["sub"]))

    if settings.APP_ENV == "development":
        return development_identity

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_farmer(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> UUID:
    """Resolve the authenticated farmer from a JWT or development fallback."""
    return _identity_from_credentials(
        credentials, {"farmer", "dashboard", "expert"}, DEVELOPMENT_FARMER_ID, "Farmer"
    )


def get_current_expert(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> UUID:
    """Resolve an expert identity from a JWT or development fallback."""
    return _identity_from_credentials(
        credentials, {"expert", "dashboard"}, DEVELOPMENT_EXPERT_ID, "Expert"
    )


def get_current_dashboard_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> UUID:
    """Resolve an official dashboard identity from a JWT or development fallback."""
    return _identity_from_credentials(
        credentials,
        {"dashboard", "expert"},
        DEVELOPMENT_DASHBOARD_USER_ID,
        "Dashboard user",
    )


def get_optional_farmer_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> UUID | None:
    """Resolve farmer ID if token has role 'farmer'; returns None for official dashboard/expert or dev mode."""
    if credentials:
        payload = decode_access_token(credentials.credentials)
        if payload.get("role") == "farmer":
            return UUID(str(payload["sub"]))
        return None
    if settings.APP_ENV == "development":
        return None
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )

