"""CLI script to reset and re-seed PaisaKavach synthetic demo data."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.seed import seed_demo_data  # noqa: E402
from app.database.session import SessionLocal, init_db  # noqa: E402


def main() -> None:
    init_db()
    with SessionLocal() as db:
        result = seed_demo_data(db, force_reset=True)
    print(f"PaisaKavach demo data reset complete: {result}")


if __name__ == "__main__":
    main()
