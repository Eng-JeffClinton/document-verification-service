from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Import models so they register on Base.metadata (needed for Alembic autogenerate).
from app.models import audit_log, document, institution, payment, template, user  # noqa: E402, F401