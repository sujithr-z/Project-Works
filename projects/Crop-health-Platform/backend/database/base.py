# backend/database/base.py

"""
Declarative Base for SQLAlchemy ORM models.

All models in `backend/models/` inherit from this Base class.
Follows SQLAlchemy 2.0 DeclarativeBase architecture.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models in Crop Health Platform V1.1."""
    pass
