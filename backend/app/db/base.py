from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Import models so they register on Base.metadata (needed for Alembic autogenerate).
from app.models import (  # noqa: E402, F401
    api_key,
    audit_log,
    document,
    institution,
    payment,
    template,
    user,
    webhook,
)