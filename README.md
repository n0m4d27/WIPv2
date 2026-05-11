# Task Ledger

A lightweight, local-first desktop task tracker built with Python, PySide6, and SQLite.

Task Ledger tracks operational work, deadlines, ownership, and progress. It is intentionally simple, single-user, and offline.

## Requirements

- Python 3.11+
- Windows (primary target); macOS / Linux should also work.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

From the repo root:

```powershell
python -m task_ledger
```

The SQLite database is created automatically at `data/task_ledger.sqlite` on first launch. CSV exports are written under `exports/`.

## Tests

```powershell
pytest
```

## Project layout

```
task_ledger/
  app/
    config/        path resolution
    database/      engine, session, schema init
    models/        SQLAlchemy ORM
    repositories/  thin DB access helpers
    services/      task ops, queries, csv export, numbering
    ui/
      dialogs/
      views/       tasks tab, calendar tab, dashboard tab, detail panel
      widgets/     filter sidebar, todo list, note list
      main_window.py
    utils/
  __main__.py
data/              SQLite database (gitignored)
exports/           CSV output (gitignored)
tests/             pytest
```

## V1 scope

See [Initial_Plan.md](Initial_Plan.md) for the full V1 specification, non-goals, and architectural constraints.

## Manual test checklist

- Create a task; confirm `task_number` is assigned and unique.
- Edit fields; confirm persistence after restart.
- Add a todo, toggle completed, reorder; confirm order survives restart.
- Append notes; confirm timestamps and append-only behavior.
- Filter by Status, Priority, Area, Due Today, Overdue; confirm result counts.
- Search by title / description fragment; confirm `LIKE` match.
- Calendar: dates with due tasks are highlighted; click date to see tasks; open task.
- Dashboard: Overdue, Due Today, Recently Closed, Open count populate correctly.
- CSV export (filtered and all); open the file and verify columns.
