"""Generate unique human-readable task numbers like `T-00001`.

A simple monotonic counter over the highest existing number is sufficient
for a single-user app. We never reuse numbers.
"""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Task


PREFIX = "T-"
PADDING = 5
_PATTERN = re.compile(rf"^{re.escape(PREFIX)}(\d+)$")


def next_task_number(session: Session) -> str:
    """Return the next available task number, e.g. `T-00007`."""
    rows = session.execute(select(Task.task_number)).scalars().all()
    max_n = 0
    for value in rows:
        if value is None:
            continue
        match = _PATTERN.match(value)
        if match:
            n = int(match.group(1))
            if n > max_n:
                max_n = n
    return f"{PREFIX}{max_n + 1:0{PADDING}d}"
