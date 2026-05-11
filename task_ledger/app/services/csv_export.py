"""CSV export. Stdlib csv only, UTF-8 with BOM for Excel friendliness."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

from ..config.paths import EXPORTS_DIR, ensure_dirs
from ..models import Task


COLUMNS: tuple[str, ...] = (
    "task_number",
    "title",
    "status",
    "priority",
    "area",
    "requestor",
    "owner",
    "received_date",
    "due_date",
    "closed_date",
    "created_at",
    "updated_at",
    "description",
)


def _row(task: Task) -> list[str]:
    def fmt(value) -> str:
        if value is None:
            return ""
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return str(value)

    return [
        task.task_number,
        task.title,
        task.status.value,
        task.priority.value,
        task.area,
        task.requestor,
        task.owner,
        fmt(task.received_date),
        fmt(task.due_date),
        fmt(task.closed_date),
        fmt(task.created_at),
        fmt(task.updated_at),
        task.description.replace("\r\n", "\n"),
    ]


def export_tasks_to_csv(tasks: Iterable[Task], destination: Optional[Path] = None) -> Path:
    """Write tasks to a CSV file and return the path."""
    ensure_dirs()
    if destination is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        destination = EXPORTS_DIR / f"tasks_{stamp}.csv"
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    # utf-8-sig so Excel opens accented characters correctly on Windows.
    with destination.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(COLUMNS)
        for task in tasks:
            writer.writerow(_row(task))
    return destination
