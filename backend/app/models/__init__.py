"""SQLAlchemy ORM models package.

Phase 1 establishes Base and TimestampMixin. Domain tables will be added in Phase 2
after schema and university rules verification.
"""

from app.core.database import Base
from app.models.base import TimestampMixin

__all__ = ["Base", "TimestampMixin"]
