"""Shared task list queries used by tabs, filter sidebar, and dashboard."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Iterable, Optional, Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ..models import Task, TaskPriority, TaskStatus
from ..models.enums import OPEN_STATUSES


@dataclass
class TaskFilter:
    """Composable filters for the task list."""

    statuses: Sequence[TaskStatus] = field(default_factory=tuple)
    priorities: Sequence[TaskPriority] = field(default_factory=tuple)
    areas: Sequence[str] = field(default_factory=tuple)
    due_today: bool = False
    overdue: bool = False
    search: str = ""

    def is_empty(self) -> bool:
        return not (
            self.statuses
            or self.priorities
            or self.areas
            or self.due_today
            or self.overdue
            or self.search.strip()
        )


def list_tasks(session: Session, flt: Optional[TaskFilter] = None) -> list[Task]:
    """Return tasks matching `flt`, ordered by due date then number."""
    stmt = select(Task).options(selectinload(Task.todos), selectinload(Task.notes))
    flt = flt or TaskFilter()

    if flt.statuses:
        stmt = stmt.where(Task.status.in_(list(flt.statuses)))
    if flt.priorities:
        stmt = stmt.where(Task.priority.in_(list(flt.priorities)))
    if flt.areas:
        stmt = stmt.where(Task.area.in_(list(flt.areas)))

    today = date.today()
    if flt.due_today:
        stmt = stmt.where(Task.due_date == today)
    if flt.overdue:
        # Overdue = past due AND not yet closed.
        stmt = stmt.where(Task.due_date != None)  # noqa: E711
        stmt = stmt.where(Task.due_date < today)
        stmt = stmt.where(Task.status != TaskStatus.CLOSED)

    term = flt.search.strip()
    if term:
        like = f"%{term}%"
        stmt = stmt.where(
            or_(
                Task.title.like(like),
                Task.description.like(like),
                Task.task_number.like(like),
                Task.requestor.like(like),
                Task.owner.like(like),
                Task.area.like(like),
            )
        )

    # Stable ordering: tasks with a due date first, then by due date, then number.
    stmt = stmt.order_by(
        (Task.due_date.is_(None)).asc(),
        Task.due_date.asc(),
        Task.task_number.asc(),
    )
    return list(session.execute(stmt).scalars().all())


def get_task(session: Session, task_id: int) -> Optional[Task]:
    stmt = (
        select(Task)
        .where(Task.id == task_id)
        .options(selectinload(Task.todos), selectinload(Task.notes))
    )
    return session.execute(stmt).scalar_one_or_none()


# --------------------------------------------------------------------- dashboard / calendar


def overdue_tasks(session: Session) -> list[Task]:
    return list_tasks(session, TaskFilter(overdue=True))


def tasks_due_today(session: Session) -> list[Task]:
    return list_tasks(session, TaskFilter(due_today=True))


def recently_closed_tasks(session: Session, limit: int = 10) -> list[Task]:
    stmt = (
        select(Task)
        .where(Task.status == TaskStatus.CLOSED)
        .order_by(Task.closed_date.desc().nulls_last(), Task.updated_at.desc())
        .limit(limit)
    )
    return list(session.execute(stmt).scalars().all())


def open_task_count(session: Session) -> int:
    stmt = select(Task).where(Task.status.in_(list(OPEN_STATUSES)))
    return len(session.execute(stmt).scalars().all())


def tasks_with_due_date_in_month(session: Session, year: int, month: int) -> list[Task]:
    """Return tasks whose `due_date` falls in the given month."""
    from calendar import monthrange

    first = date(year, month, 1)
    last = date(year, month, monthrange(year, month)[1])
    stmt = (
        select(Task)
        .where(Task.due_date != None)  # noqa: E711
        .where(Task.due_date >= first)
        .where(Task.due_date <= last)
        .order_by(Task.due_date.asc(), Task.task_number.asc())
    )
    return list(session.execute(stmt).scalars().all())


def distinct_areas(session: Session) -> list[str]:
    rows = session.execute(select(Task.area).distinct()).scalars().all()
    return sorted({(a or "").strip() for a in rows if (a or "").strip()})


def collect_areas(tasks: Iterable[Task]) -> list[str]:
    return sorted({(t.area or "").strip() for t in tasks if (t.area or "").strip()})
