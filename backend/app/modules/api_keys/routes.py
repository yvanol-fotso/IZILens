from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.enums import UserRole
from app.core.database import get_db
from app.core.dependencies import require_access
from app.core.principal import Principal
from app.modules.api_keys import service
from app.modules.api_keys.schemas import ApiKeyRead

router = APIRouter(prefix="/api-keys", tags=["Clés API"])
admin_only = require_access(UserRole.ADMIN)


@router.get("/overview", summary="Clé sandbox (toujours copiable) et clé Live (après abonnement)")
def overview(principal: Principal = Depends(admin_only), db: Session = Depends(get_db)):
    return service.overview(db, principal)


@router.post("/{environment}/rotate", summary="Remplacer la clé d'un environnement (l'ancienne cesse de fonctionner)")
def rotate(environment: str, principal: Principal = Depends(admin_only), db: Session = Depends(get_db)):
    return service.rotate(db, principal, environment)


@router.get("", response_model=list[ApiKeyRead], summary="Historique des clés de l'organisation")
def list_api_keys(principal: Principal = Depends(admin_only), db: Session = Depends(get_db)):
    return service.list_api_keys(db, principal)
