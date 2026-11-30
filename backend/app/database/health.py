"""Database health checks (no queries in route handlers)."""

from sqlalchemy import text
from sqlalchemy.orm import Session


def check_database_connection(db: Session) -> bool:
    """Return True when MySQL accepts a simple connectivity probe."""
    result = db.execute(text("SELECT 1"))
    value = result.scalar_one()
    return bool(value == 1)
