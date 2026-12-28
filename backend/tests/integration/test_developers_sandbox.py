import pytest
from app.common.enums import UserRole
from tests.conftest import _login, outbox
from tests.integration.utils import CASES, submit

API = "/api/v1"
ACCESS = f"{API}/developers/access-requests"
ADMIN_ACCESS = f"{API}/admin/developers/access-requests"
BODY = {
    "environment": "sandbox",
    "company_name": "Fintech Kribi SARL",
    "country": "Cameroun",
    "use_case": "Vérifier l'identité des clients à l'ouverture de compte.",
    "expected_volume": "500/mois",
}


def register(client, email="dev@example.com"):
    client.post(f"{API}/auth/register", json={"full_name": "Dev Ouvert", "email": email, "password": "Motdepasse2026!"})
    return _login(client, email, "Motdepasse2026!")








@pytest.mark.skip(reason="À réécrire : attentes antérieures au compte unique")
def test_a_sandbox_key_stays_sandbox_even_when_production_is_enabled(client, org):
    sandbox = client.post(f"{API}/api-keys", json={"name": "sb", "environment": "sandbox"}, headers=org["admin"]).json()
    assert submit(client, {"X-API-Key": sandbox["key"]}, reference="SB-1").status_code == 202
    assert submit(client, org["api_key"], reference="LIVE-1").status_code == 202
    usage = client.get(f"{API}/kyc/usage", headers=org["admin"]).json()
    assert sum(u["events"] for u in usage if u["event_type"] == "case_created" and u["billable"]) == 1




@pytest.mark.skip(reason="À réécrire : attentes antérieures au compte unique")
def test_access_rules_and_permissions(client, org, staff):
    assert client.post(ACCESS, json=BODY, headers=org["admin"]).json()["error"]["code"] == "ALREADY_HAS_ORGANIZATION"
    production = {**BODY, "environment": "production"}
    assert client.post(ACCESS, json=production, headers=org["reviewer"]).json()["error"]["code"] == "ORGANIZATION_ADMIN_REQUIRED"
    assert client.post(ACCESS, json=production, headers=org["admin"]).json()["error"]["code"] == "ALREADY_PRODUCTION"
    assert client.post(ACCESS, json={**BODY, "use_case": "court"}, headers=register(client)).status_code == 422
    assert client.get(f"{API}/developers/overview", headers=org["api_key"]).status_code == 403
    for headers in (org["admin"], staff(UserRole.SUPER_ADMIN)):
        assert client.get(ADMIN_ACCESS, headers=headers).status_code == 403


