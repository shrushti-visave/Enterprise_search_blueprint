import pytest

from app.main import app
from app.security.auth import get_current_principal
from app.security.models import Principal


@pytest.fixture(autouse=True)
def authenticated_local_test_principal():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        subject="test-user",
        tenant_id="test-tenant",
        roles=frozenset({"Engineering", "Legal"}),
        department="Engineering",
        clearance="Restricted",
    )
    yield
    app.dependency_overrides.pop(get_current_principal, None)
