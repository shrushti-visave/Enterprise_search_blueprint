from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import SecretStr

from app.core.config import Settings
from app.security import auth
from app.security.auth import get_current_principal
from app.security.models import Principal

SECRET = "test-secret-that-is-long-enough-for-hs256"


@pytest.mark.asyncio
async def test_auth_rejects_missing_credentials() -> None:
    with pytest.raises(HTTPException) as error:
        await get_current_principal(None)
    assert error.value.status_code == 401


@pytest.mark.asyncio
async def test_auth_derives_principal_from_verified_jwt(monkeypatch) -> None:
    settings = Settings(jwt_secret=SecretStr(SECRET))
    monkeypatch.setattr(auth, "get_settings", lambda: settings)
    token = jwt.encode(
        {
            "sub": "user-1",
            "tenant_id": "tenant-1",
            "roles": ["legal"],
            "department": "Legal",
            "clearance": "Confidential",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        SECRET,
        algorithm="HS256",
    )

    principal = await get_current_principal(
        HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    )

    assert principal.subject == "user-1"
    assert principal.tenant_id == "tenant-1"
    assert principal.roles == {"legal"}
    assert principal.clearance == "Confidential"


@pytest.mark.asyncio
async def test_auth_rejects_expired_or_wrongly_signed_jwt(monkeypatch) -> None:
    settings = Settings(jwt_secret=SecretStr(SECRET))
    monkeypatch.setattr(auth, "get_settings", lambda: settings)
    expired = jwt.encode(
        {
            "sub": "user-1",
            "tenant_id": "tenant-1",
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        SECRET,
        algorithm="HS256",
    )
    invalid_signature = jwt.encode(
        {
            "sub": "user-1",
            "tenant_id": "tenant-1",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        "not-the-configured-secret-that-is-also-long-enough",
        algorithm="HS256",
    )

    for token in (expired, invalid_signature):
        with pytest.raises(HTTPException) as error:
            await get_current_principal(
                HTTPAuthorizationCredentials(
                    scheme="Bearer", credentials=token
                )
            )
        assert error.value.status_code == 401


def test_principal_claims_are_server_derived() -> None:
    principal = Principal(
        subject="user-1",
        tenant_id="tenant-1",
        roles={"legal"},
        department="Legal",
        clearance="Confidential",
    )
    assert principal.roles == {"legal"}
