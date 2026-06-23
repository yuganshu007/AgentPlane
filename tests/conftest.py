from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api-python"))
sys.path.insert(0, str(ROOT / "packages" / "policy-engine"))
sys.path.insert(0, str(ROOT / "packages" / "tool-router"))
sys.path.insert(0, str(ROOT / "packages" / "eval-runner"))
sys.path.insert(0, str(ROOT / "packages" / "trace-sdk"))
sys.path.insert(0, str(ROOT / "packages" / "reliability"))
sys.path.insert(0, str(ROOT / "scripts"))

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

import db  # noqa: E402
from sqlmodel import SQLModel  # noqa: E402


def reset_database() -> None:
    db.reset_engine()
    import models  # noqa: F401, E402

    SQLModel.metadata.create_all(db.get_engine())
