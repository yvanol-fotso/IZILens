from tests.helpers import make_image
from tests.integration.utils import CASES, case, codes, submit

ADMIN = "/api/v1/admin"


def review_case(client, org, **kwargs):
    created = submit(client, org["api_key"], **kwargs).json()["id"]
    assert case(client, org["api_key"], created)["status"] == "manual_review"
    return created


def journey_id(client, super_admin, organization_id=None):
    journeys = client.get(f"{ADMIN}/kyc/journeys", headers=super_admin).json()
    return next(j["id"] for j in journeys if j["organization_id"] == organization_id)


def patch_journey(client, super_admin, **changes):
    response = client.patch(f"{ADMIN}/kyc/journeys/{journey_id(client, super_admin)}", json=changes, headers=super_admin)
    assert response.status_code == 200, response.text
    return response.json()














def test_backoffice_is_closed_to_clients_and_open_to_platform_roles(client, org, platform, super_admin):
    for who in ("admin", "reviewer", "viewer", "api_key"):
        assert client.get(f"{ADMIN}/kyc/cases", headers=org[who]).status_code == 403
    assert client.get(f"{ADMIN}/kyc/cases", headers=platform).status_code == 200
    assert client.get("/api/v1/kyc/cases", headers=platform).status_code == 403








