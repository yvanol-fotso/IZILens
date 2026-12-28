from sqlalchemy.orm import Session

from app.core.database import get_engine
from app.modules.organizations.models import Organization
from tests.integration.utils import CASES, case, submit


def test_client_case_returns_data_and_images_without_review(client, org):
    detail = case(client, org["admin"], submit(client, org["api_key"]).json()["id"])
    assert detail["status"] == "done"
    assert not {"assign", "decide", "request_action"} & set(detail["allowed_actions"])
    assert "view_documents" in detail["allowed_actions"] and detail["documents"]
    url = f"{CASES}/{detail['id']}/documents/{detail['documents'][0]['id']}/content"
    assert client.get(url, headers=org["admin"]).status_code == 200


def test_another_account_cannot_read_the_case(client, make_org):
    owner, other = make_org("owner"), make_org("other")
    case_id = submit(client, owner["api_key"]).json()["id"]
    assert client.get(f"{CASES}/{case_id}", headers=other["admin"]).status_code == 404


def test_disabled_organization_loses_api_access(client, org):
    with Session(get_engine()) as db:
        db.query(Organization).filter_by(slug="alpha").update({"is_active": False})
        db.commit()
    assert client.get(CASES, headers=org["api_key"]).status_code == 401
    assert client.get(CASES, headers=org["admin"]).status_code == 403
