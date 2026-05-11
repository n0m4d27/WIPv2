"""Task model."""

from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

from sqlalchemy import Date, DateTime, Enum as SAEnum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base
from .enums import TaskPriority, TaskStatus


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(TaskStatus, native_enum=False, length=32),
        nullable=False,
        default=TaskStatus.OPEN,
        index=True,
    )
    priority: Mapped[TaskPriority] = mapped_column(
        SAEnum(TaskPriority, native_enum=False, length=8),
        nullable=False,
        default=TaskPriority.P3,
        index=True,
    )

    area: Mapped[str] = mapped_column(String(64), nullable=False, default="", index=True)
    requestor: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    owner: Mapped[str] = mapped_column(String(64), nullable=False, default="")

    received_date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    closed_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    todos: Mapped[List["Todo"]] = relationship(  # noqa: F821
        "Todo",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="Todo.sort_order",
    )
    notes: Mapped[List["Note"]] = relationship(  # noqa: F821
        "Note",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="Note.created_at",
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<Task {self.task_number} {self.title!r} status={self.status.value}>"
