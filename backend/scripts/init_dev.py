"""Initialize local development prerequisites."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(command: list[str]) -> None:
    print(f"+ {' '.join(command)}")
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    run([sys.executable, "scripts/wait_for_database.py"])
    run(["alembic", "upgrade", "head"])
    print("Development database initialization complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
