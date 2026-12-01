from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.core.types import JsonType


def _default_modules() -> list[str]:
    from app.common.constants import default_modules

    return default_modules()


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    enabled_modules: Mapped[list[str]] = mapped_column(JsonType, default=_default_modules)
    production_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
