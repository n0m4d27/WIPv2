"""Filesystem locations used by the application.

The data and exports directories live next to the repo root so the app is
easy to inspect by a single developer (per the project philosophy).
"""

from __future__ import annotations

from pathlib import Path


# Repo root = parent of the `task_ledger` package directory.
REPO_ROOT: Path = Path(__file__).resolve().parents[3]

DATA_DIR: Path = REPO_ROOT / "data"
EXPORTS_DIR: Path = REPO_ROOT / "exports"

DB_PATH: Path = DATA_DIR / "task_ledger.sqlite"


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
