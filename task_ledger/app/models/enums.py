"""String-valued enums used by tasks.

Stored as plain strings in SQLite so the database stays inspectable.
"""

from __future__ import annotations

from enum import Enum


class TaskStatus(str, Enum):
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    WAITING = "Waiting"
    CLOSED = "Closed"


class TaskPriority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"
    P5 = "P5"


OPEN_STATUSES: tuple[TaskStatus, ...] = (
    TaskStatus.OPEN,
    TaskStatus.IN_PROGRESS,
    TaskStatus.WAITING,
)
