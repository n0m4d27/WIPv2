from datetime import date

from task_ledger.app.services.task_numbering import next_task_number
from task_ledger.app.services.task_ops import TaskDraft, create_task


def test_first_task_number_starts_at_one(session):
    assert next_task_number(session) == "T-00001"


def test_task_numbers_are_monotonic_and_unique(session):
    numbers = []
    for i in range(5):
        task = create_task(session, TaskDraft(title=f"task {i}", received_date=date.today()))
        numbers.append(task.task_number)
    session.commit()

    assert numbers == ["T-00001", "T-00002", "T-00003", "T-00004", "T-00005"]
    assert len(set(numbers)) == len(numbers)
    assert next_task_number(session) == "T-00006"


def test_numbering_skips_non_matching_existing_values(session):
    # Manually insert a malformed task_number and verify the generator ignores it.
    from task_ledger.app.models import Task, TaskPriority, TaskStatus

    odd = Task(
        task_number="LEGACY-1",
        title="legacy",
        status=TaskStatus.OPEN,
        priority=TaskPriority.P3,
    )
    session.add(odd)
    session.flush()
    assert next_task_number(session) == "T-00001"
