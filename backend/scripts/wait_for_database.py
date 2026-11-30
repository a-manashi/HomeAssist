"""Wait until MySQL accepts connections."""

from __future__ import annotations

import sys
import time

from sqlalchemy import create_engine, text

from app.core.config import get_settings


def main() -> int:
    settings = get_settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    attempts = 30
    for attempt in range(1, attempts + 1):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            print(f"Database ready after {attempt} attempt(s)")
            return 0
        except Exception as exc:  # noqa: BLE001
            print(f"Waiting for database ({attempt}/{attempts}): {type(exc).__name__}")
            time.sleep(2)
    print("Database did not become ready in time", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
