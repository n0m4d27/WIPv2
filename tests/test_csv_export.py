import csv
from datetime import date

from task_ledger.app.models import TaskPriority, TaskStatus
from task_ledger.app.services.csv_export import COLUMNS, export_tasks_to_csv
from task_ledger.app.services.task_ops import TaskDraft, create_task


def test_export_writes_header_and_rows(tmp_path, session):
    create_task(session, TaskDraft(title="a", area="Finance",
                                   priority=TaskPriority.P1,
                                   status=TaskStatus.OPEN,
                                   received_date=date(2025, 1, 2),
                                   due_date=date(2025, 1, 10)))
    create_task(session, TaskDraft(title="b", area="Ops",
                                   priority=TaskPriority.P3,
                                   status=TaskStatus.CLOSED,
                                   received_date=date(2025, 1, 2),
                                   closed_date=date(2025, 1, 11)))
    session.commit()

    from task_ledger.app.services.task_queries import list_tasks
    tasks = list_tasks(session)

    destination = tmp_path / "out.csv"
    written = export_tasks_to_csv(tasks, destination)
    assert written == destination
    assert written.exists()

    with written.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        rows = list(reader)

    assert rows[0] == list(COLUMNS)
    assert len(rows) == 1 + 2
    titles = {row[1] for row in rows[1:]}
    assert titles == {"a", "b"}


def test_export_handles_no_tasks(tmp_path):
    destination = tmp_path / "empty.csv"
    written = export_tasks_to_csv([], destination)
    assert written.exists()
    with written.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows == [list(COLUMNS)]
