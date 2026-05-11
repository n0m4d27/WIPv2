from datetime import date, timedelta

from task_ledger.app.models import TaskPriority, TaskStatus
from task_ledger.app.services.task_ops import TaskDraft, create_task, update_task
from task_ledger.app.services.task_queries import (
    TaskFilter,
    distinct_areas,
    list_tasks,
    open_task_count,
    overdue_tasks,
    recently_closed_tasks,
    tasks_due_today,
    tasks_with_due_date_in_month,
)


def _make(session, **kw):
    base = dict(title="t", status=TaskStatus.OPEN, priority=TaskPriority.P3,
                area="ops", requestor="r", owner="o", received_date=date.today(),
                due_date=None, closed_date=None)
    base.update(kw)
    return create_task(session, TaskDraft(**base))


def test_list_tasks_filters_by_status(session):
    a = _make(session, title="a", status=TaskStatus.OPEN)
    b = _make(session, title="b", status=TaskStatus.IN_PROGRESS)
    _make(session, title="c", status=TaskStatus.CLOSED)
    session.commit()

    result = list_tasks(session, TaskFilter(statuses=(TaskStatus.OPEN, TaskStatus.IN_PROGRESS)))
    titles = {t.title for t in result}
    assert titles == {"a", "b"}
    assert {t.id for t in result} >= {a.id, b.id}


def test_list_tasks_filters_by_priority_and_area(session):
    _make(session, title="a", priority=TaskPriority.P1, area="Finance")
    _make(session, title="b", priority=TaskPriority.P2, area="Finance")
    _make(session, title="c", priority=TaskPriority.P1, area="Ops")
    session.commit()

    result = list_tasks(session, TaskFilter(priorities=(TaskPriority.P1,), areas=("Finance",)))
    assert [t.title for t in result] == ["a"]


def test_due_today_and_overdue(session):
    today = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)

    _make(session, title="due-today", due_date=today)
    _make(session, title="overdue", due_date=yesterday)
    _make(session, title="closed-overdue", due_date=yesterday, status=TaskStatus.CLOSED,
          closed_date=today)
    _make(session, title="future", due_date=tomorrow)
    session.commit()

    today_only = [t.title for t in tasks_due_today(session)]
    assert today_only == ["due-today"]

    overdue = [t.title for t in overdue_tasks(session)]
    assert overdue == ["overdue"]


def test_search_matches_title_description_and_number(session):
    a = _make(session, title="Renewal contract", description="vendor X")
    b = _make(session, title="Audit", description="VENDOR Y notes")
    _make(session, title="Other", description="unrelated")
    session.commit()

    by_title = list_tasks(session, TaskFilter(search="renewal"))
    assert [t.id for t in by_title] == [a.id]

    by_desc = list_tasks(session, TaskFilter(search="VENDOR"))
    assert {t.id for t in by_desc} == {a.id, b.id}

    by_number = list_tasks(session, TaskFilter(search=a.task_number))
    assert [t.id for t in by_number] == [a.id]


def test_open_task_count_excludes_closed(session):
    _make(session, title="a", status=TaskStatus.OPEN)
    _make(session, title="b", status=TaskStatus.IN_PROGRESS)
    _make(session, title="c", status=TaskStatus.WAITING)
    _make(session, title="d", status=TaskStatus.CLOSED, closed_date=date.today())
    session.commit()

    assert open_task_count(session) == 3


def test_recently_closed_orders_by_closed_date_desc(session):
    a = _make(session, title="a", status=TaskStatus.CLOSED, closed_date=date(2024, 1, 1))
    b = _make(session, title="b", status=TaskStatus.CLOSED, closed_date=date(2024, 2, 1))
    c = _make(session, title="c", status=TaskStatus.CLOSED, closed_date=date(2024, 3, 1))
    session.commit()

    result = recently_closed_tasks(session, limit=2)
    assert [t.id for t in result] == [c.id, b.id]
    assert a.id not in {t.id for t in result}


def test_tasks_with_due_date_in_month(session):
    target = date(2025, 6, 15)
    _make(session, title="in-month-1", due_date=date(2025, 6, 1))
    _make(session, title="in-month-2", due_date=target)
    _make(session, title="prev-month", due_date=date(2025, 5, 31))
    _make(session, title="next-month", due_date=date(2025, 7, 1))
    _make(session, title="no-due", due_date=None)
    session.commit()

    result = tasks_with_due_date_in_month(session, 2025, 6)
    titles = [t.title for t in result]
    assert titles == ["in-month-1", "in-month-2"]


def test_distinct_areas_skips_blank(session):
    _make(session, title="a", area="Finance")
    _make(session, title="b", area="Operations")
    _make(session, title="c", area="Finance")
    _make(session, title="d", area="")
    session.commit()

    assert distinct_areas(session) == ["Finance", "Operations"]


def test_status_transition_via_update_task_affects_filters(session):
    today = date.today()
    task = _make(session, title="t", due_date=today - timedelta(days=2))
    session.commit()
    assert task.title in {t.title for t in overdue_tasks(session)}

    # Close it; should disappear from overdue.
    update_task(
        session,
        task,
        TaskDraft(
            title="t",
            status=TaskStatus.CLOSED,
            priority=TaskPriority.P3,
            received_date=today,
            due_date=today - timedelta(days=2),
        ),
    )
    session.commit()
    assert task.title not in {t.title for t in overdue_tasks(session)}
