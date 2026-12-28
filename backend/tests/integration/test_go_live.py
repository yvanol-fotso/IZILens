import uuid

import pytest
from sqlalchemy.orm import Session

from app.common.enums import UserRole
from app.core.database import get_engine
from app.core.time import utcnow
from app.modules.biometrics.liveness.models import LivenessSession
from app.modules.credits.service import start_trial
from app.modules.organizations.models import Organization
from tests.helpers import files, form
from tests.integration.utils import CASES


@pytest.mark.parametrize("role", [UserRole.SUPER_ADMIN, UserRole.PLATFORM_COMPLIANCE])
def test_kafintech_validates_go_live_identity(client, org, staff, role):
    with Session(get_engine()) as db:
        start_trial(db, db.get(Organization, uuid.UUID(org["organization"]["id"])))
        db.commit()
    created = client.post("/api/v1/credits/go-live/identity", files=files(), data=form(), headers=org["admin"])
    assert created.status_code == 202, created.text
    case_id, back = created.json()["id"], staff(role)
    url = f"/api/v1/admin/kyc/cases/{case_id}"
    detail = client.get(url, headers=back).json()
    assert detail["status"] == "manual_review" and "decide" in detail["allowed_actions"]
    assert client.post(f"{CASES}/{case_id}/decision", json={"decision": "approved"}, headers=org["admin"]).status_code == 404
    assert client.post(f"{url}/decision", json={"decision": "approved"}, headers=org["admin"]).status_code == 403
    approval = client.post(f"{url}/decision", json={"decision": "approved"}, headers=back)
    assert approval.json()["error"]["code"] == "REQUIRED_CHECKS_NOT_SATISFIED"
    with Session(get_engine()) as db:
        db.add(
            LivenessSession(
                case_id=uuid.UUID(case_id),
                organization_id=uuid.UUID(org["organization"]["id"]),
                token_hash=uuid.uuid4().hex,
                status="passed",
                expires_at=utcnow(),
                created_by="test",
            )
        )
        db.commit()
    decided = client.post(f"{url}/decision", json={"decision": "approved", "reason": "Identité vérifiée"}, headers=back)
    assert decided.status_code == 200, decided.text
    overview = client.get("/api/v1/credits/overview", headers=org["admin"]).json()
    assert overview["live_status"] == "identity_approved"
