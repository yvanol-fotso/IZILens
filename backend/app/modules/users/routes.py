from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_principal
from app.core.principal import Principal
from app.modules.users import service
from app.modules.users.schemas import ProfileUpdate, UserRead

router = APIRouter(prefix="/users", tags=["Utilisateurs"])


@router.patch("/me", response_model=UserRead, summary="Modifier son profil")
def update_me(payload: ProfileUpdate, principal: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return service.update_profile(db, principal, payload.full_name)
