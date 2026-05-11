"""Task / Todo / Note write operations.

Thin functions over a SQLAlchemy session. No abstraction layer; callers
own the session and commit boundary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

from sqlalchemy.orm import Session

from ..models import Note, Task, TaskPriority, TaskStatus, Todo
from .task_numbering import next_task_number


@dataclass
class TaskDraft:
    """Plain payload for creating / updating a task."""

    title: str
    description: str = ""
    status: TaskStatus = TaskStatus.OPEN
    priority: TaskPriority = TaskPriority.P3
    area: str = ""
    requestor: str = ""
    owner: str = ""
    received_date: date = field(default_factory=date.today)
    due_date: Optional[date] = None
    closed_date: Optional[date] = None


def create_task(session: Session, draft: TaskDraft) -> Task:
    if not draft.title.strip():
        raise ValueError("Task title is required.")

    task = Task(
        task_number=next_task_number(session),
        title=draft.title.strip(),
        description=draft.description,
        status=draft.status,
        priority=draft.priority,
        area=draft.area.strip(),
        requestor=draft.requestor.strip(),
        owner=draft.owner.strip(),
        received_date=draft.received_date,
        due_date=draft.due_date,
        closed_date=_resolve_closed_date(draft.status, draft.closed_date),
    )
    session.add(task)
    session.flush()
    return task


def update_task(session: Session, task: Task, draft: TaskDraft) -> Task:
    if not draft.title.strip():
        raise ValueError("Task title is required.")

    task.title = draft.title.strip()
    task.description = draft.description
    task.priority = draft.priority
    task.area = draft.area.strip()
    task.requestor = draft.requestor.strip()
    task.owner = draft.owner.strip()
    task.received_date = draft.received_date
    task.due_date = draft.due_date

    # Status transition rules: auto-stamp/clear closed_date.
    new_status = draft.status
    if new_status == TaskStatus.CLOSED and task.status != TaskStatus.CLOSED:
        task.closed_date = draft.closed_date or date.today()
    elif new_status != TaskStatus.CLOSED and task.status == TaskStatus.CLOSED:
        task.closed_date = None
    elif draft.closed_date is not None:
        task.closed_date = draft.closed_date
    task.status = new_status

    task.updated_at = datetime.utcnow()
    return task


def delete_task(session: Session, task: Task) -> None:
    session.delete(task)


def _resolve_closed_date(status: TaskStatus, supplied: Optional[date]) -> Optional[date]:
    if status == TaskStatus.CLOSED:
        return supplied or date.today()
    return None


# --------------------------------------------------------------------- todos


def add_todo(session: Session, task: Task, text: str, due_date: Optional[date] = None) -> Todo:
    text = text.strip()
    if not text:
        raise ValueError("Todo text is required.")
    max_order = max((t.sort_order for t in task.todos), default=-1)
    todo = Todo(
        text=text,
        completed=False,
        due_date=due_date,
        sort_order=max_order + 1,
    )
    task.todos.append(todo)
    session.flush()
    return todo


def update_todo(
    session: Session,
    todo: Todo,
    *,
    text: Optional[str] = None,
    completed: Optional[bool] = None,
    due_date: Optional[date] = None,
    clear_due_date: bool = False,
) -> Todo:
    if text is not None:
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Todo text is required.")
        todo.text = cleaned
    if completed is not None:
        todo.completed = completed
    if clear_due_date:
        todo.due_date = None
    elif due_date is not None:
        todo.due_date = due_date
    return todo


def delete_todo(session: Session, todo: Todo) -> None:
    # `delete-orphan` removes the row when we detach from the parent collection.
    if todo.task is not None and todo in todo.task.todos:
        todo.task.todos.remove(todo)
    else:
        session.delete(todo)


def reorder_todos(session: Session, task: Task, ordered_ids: list[int]) -> None:
    """Apply `sort_order` to match the given id sequence. Unknown ids are ignored."""
    by_id = {t.id: t for t in task.todos}
    for index, todo_id in enumerate(ordered_ids):
        todo = by_id.get(todo_id)
        if todo is not None:
            todo.sort_order = index


# --------------------------------------------------------------------- notes


def add_note(session: Session, task: Task, note_text: str) -> Note:
    cleaned = note_text.rstrip()
    if not cleaned.strip():
        raise ValueError("Note text is required.")
    note = Note(note_text=cleaned)
    task.notes.append(note)
    session.flush()
    return note
