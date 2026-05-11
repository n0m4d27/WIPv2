from datetime import date

import pytest

from task_ledger.app.models import TaskPriority, TaskStatus
from task_ledger.app.services.task_ops import (
    TaskDraft,
    add_note,
    add_todo,
    create_task,
    delete_task,
    delete_todo,
    reorder_todos,
    update_task,
    update_todo,
)


def _draft(**kwargs) -> TaskDraft:
    base = dict(title="t", description="", status=TaskStatus.OPEN, priority=TaskPriority.P3,
                area="ops", requestor="r", owner="o", received_date=date.today())
    base.update(kwargs)
    return TaskDraft(**base)


def test_create_task_requires_title(session):
    with pytest.raises(ValueError):
        create_task(session, _draft(title="   "))


def test_create_task_round_trip(session):
    task = create_task(session, _draft(title="alpha", area="Finance", owner="Alice"))
    session.commit()
    assert task.id is not None
    assert task.task_number.startswith("T-")
    assert task.area == "Finance"
    assert task.owner == "Alice"


def test_update_task_sets_closed_date_when_status_closes(session):
    task = create_task(session, _draft(title="x"))
    session.commit()
    assert task.closed_date is None

    update_task(session, task, _draft(title="x", status=TaskStatus.CLOSED))
    session.commit()
    assert task.status == TaskStatus.CLOSED
    assert task.closed_date == date.today()


def test_update_task_clears_closed_date_on_reopen(session):
    task = create_task(session, _draft(title="x", status=TaskStatus.CLOSED,
                                       closed_date=date.today()))
    session.commit()
    assert task.closed_date is not None
    update_task(session, task, _draft(title="x", status=TaskStatus.OPEN))
    session.commit()
    assert task.closed_date is None


def test_delete_task_cascades_to_children(session):
    task = create_task(session, _draft(title="x"))
    add_todo(session, task, "step 1")
    add_note(session, task, "hello")
    session.commit()
    task_id = task.id

    delete_task(session, task)
    session.commit()

    from task_ledger.app.models import Note, Task, Todo
    assert session.get(Task, task_id) is None
    assert session.query(Todo).filter_by(task_id=task_id).count() == 0
    assert session.query(Note).filter_by(task_id=task_id).count() == 0


def test_todos_get_incrementing_sort_order(session):
    task = create_task(session, _draft(title="x"))
    a = add_todo(session, task, "a")
    b = add_todo(session, task, "b")
    c = add_todo(session, task, "c")
    session.commit()
    assert [a.sort_order, b.sort_order, c.sort_order] == [0, 1, 2]


def test_reorder_todos_applies_new_order(session):
    task = create_task(session, _draft(title="x"))
    a = add_todo(session, task, "a")
    b = add_todo(session, task, "b")
    c = add_todo(session, task, "c")
    session.commit()

    reorder_todos(session, task, [c.id, a.id, b.id])
    session.commit()

    by_id = {t.id: t.sort_order for t in task.todos}
    assert by_id[c.id] == 0
    assert by_id[a.id] == 1
    assert by_id[b.id] == 2


def test_update_todo_validates_text(session):
    task = create_task(session, _draft(title="x"))
    todo = add_todo(session, task, "a")
    session.commit()

    with pytest.raises(ValueError):
        update_todo(session, todo, text="   ")


def test_delete_todo(session):
    task = create_task(session, _draft(title="x"))
    todo = add_todo(session, task, "a")
    session.commit()
    delete_todo(session, todo)
    session.commit()
    assert task.todos == []


def test_add_note_appends_with_timestamp(session):
    task = create_task(session, _draft(title="x"))
    note = add_note(session, task, "first note")
    session.commit()
    assert note.id is not None
    assert note.task_id == task.id
    assert note.created_at is not None


def test_add_note_rejects_blank(session):
    task = create_task(session, _draft(title="x"))
    with pytest.raises(ValueError):
        add_note(session, task, "   \n   ")
