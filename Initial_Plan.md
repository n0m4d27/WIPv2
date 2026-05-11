# Task Ledger — V1 Foundation Plan

## Project Purpose

Task Ledger is a lightweight, local-first desktop application for tracking operational work, deadlines, ownership, and progress.

The application is intentionally designed to remain simple, maintainable, and understandable by a single developer.

This project is NOT intended to become:
- enterprise workflow software
- project portfolio management software
- team collaboration software
- a cloud platform
- an automation engine

The focus is:
- personal operational tracking
- work attribution
- scheduling awareness
- lightweight task organization
- simplicity over abstraction

---

# Core Philosophy

The previous application became overly complex because it attempted to solve future problems before validating actual workflow needs.

This rewrite follows these rules:

1. Build only what is operationally necessary.
2. Prefer straightforward code over generalized frameworks.
3. Avoid premature abstraction.
4. Avoid feature systems that require secondary support systems.
5. Keep the database understandable by inspection.
6. Keep the UI understandable by inspection.
7. Keep the application fully usable offline.
8. Optimize for maintainability over cleverness.

---

# Non-Goals (V1)

The following features are explicitly OUT OF SCOPE for V1:

- Encryption
- Password vaults
- System tray support
- Global hotkeys
- Recurring task engines
- Business-day calculations
- Holiday systems
- Parent/child task hierarchies
- Dependency graphs
- Audit logging
- Full-text search indexing
- Rich text editing
- HTML note rendering
- Bulk edit systems
- Undo frameworks
- Reminder/toast systems
- Board/Kanban views
- Outlook/email integrations
- Cloud sync
- Multi-user support
- Web application support
- REST APIs
- Plugin systems
- Attachment encryption
- Complex reporting systems
- Excel workbook generation
- Role-based permissions

If a feature introduces significant architectural complexity, it should be deferred until a real operational need is proven.

---

# Technical Stack

## Language
Python 3.11+

## GUI
PySide6

## Database
SQLite

## ORM
SQLAlchemy

## Exports
CSV only

## Platform Target
Windows desktop first

Cross-platform compatibility is desirable but not a V1 priority.

---

# High-Level Architecture

The application should be split into clear layers.

Avoid giant orchestration files.

DO NOT allow:
- `main_window.py`
- `task_service.py`

to become large "god files."

---

# Suggested Folder Structure

```text
task_ledger/
│
├── app/
│   ├── models/
│   ├── repositories/
│   ├── services/
│   ├── ui/
│   │   ├── dialogs/
│   │   ├── views/
│   │   ├── widgets/
│   │   └── main_window.py
│   ├── database/
│   ├── utils/
│   └── config/
│
├── data/
│
├── exports/
│
├── tests/
│
├── requirements.txt
│
└── README.md
```

---

# V1 Core Features

# 1. Tasks

Tasks are the central object in the application.

## Required Fields

| Field | Type |
|---|---|
| id | Integer |
| task_number | String |
| title | String |
| description | Text |
| status | Enum |
| priority | Enum |
| area | String |
| requestor | String |
| owner | String |
| received_date | Date |
| due_date | Date |
| closed_date | Date Nullable |
| created_at | DateTime |
| updated_at | DateTime |

---

## Task Statuses

Initial statuses:

- Open
- In Progress
- Waiting
- Closed

Keep statuses simple.

---

## Task Priorities

Initial priorities:

- P1
- P2
- P3
- P4
- P5

No automatic impact × urgency calculations in V1.

---

# 2. Todos

Tasks may contain checklist items.

## Todo Fields

| Field | Type |
|---|---|
| id | Integer |
| task_id | Foreign Key |
| text | String |
| completed | Boolean |
| due_date | Date Nullable |
| created_at | DateTime |

Todos should:
- support manual ordering
- remain lightweight
- avoid nested structures

No sub-todos.

---

# 3. Notes

Tasks may contain operational notes.

## Note Fields

| Field | Type |
|---|---|
| id | Integer |
| task_id | Foreign Key |
| note_text | Text |
| created_at | DateTime |

Notes should be:
- plain text only
- append-only
- timestamped

No:
- HTML
- rich text
- version history

---

# 4. Filters and Search

## Required Filters

- Status
- Priority
- Area
- Due Today
- Overdue

## Search

Use simple SQLite LIKE queries.

No:
- FTS5
- indexing engines
- ranking systems

---

# 5. Calendar View

Provide a simple calendar interface.

## Required Functionality

- Monthly calendar
- Show tasks by due date
- Click date to view tasks
- Open task from calendar

No:
- drag/drop scheduling
- overlays
- recurrence visualization
- advanced scheduling systems

---

# 6. Dashboard

Keep the dashboard minimal.

## Initial Sections

- Overdue Tasks
- Due Today
- Recently Closed
- Open Task Count

No:
- saved views
- analytics systems
- aging systems
- velocity metrics

---

# 7. CSV Export

Allow exporting task lists to CSV.

Supported exports:
- filtered task list
- all tasks

No Excel formatting support in V1.

---

# Database Design Principles

## Rules

1. Keep schema understandable.
2. Avoid excessive normalization.
3. Prefer readability over theoretical purity.
4. Avoid generic metadata tables.
5. Avoid EAV (Entity Attribute Value) structures.
6. Avoid polymorphic table designs.

---

# UI Design Principles

## Rules

1. Keyboard-friendly first.
2. Dense operational layout is acceptable.
3. Avoid excessive animations.
4. Avoid deeply nested dialogs.
5. Avoid hidden functionality.
6. Reduce click count where practical.

---

# Suggested Main Window Layout

```text
-------------------------------------------------
| Toolbar                                       |
-------------------------------------------------
| Sidebar | Main Content Area                  |
|         |                                    |
| Filters | Task List                          |
|         |                                    |
|         |                                    |
-------------------------------------------------
| Task Detail Panel                            |
-------------------------------------------------
```

---

# Initial Tabs

Only ship these tabs initially:

1. Tasks
2. Calendar
3. Dashboard

No Board tab initially.

---

# Recommended Development Phases

# Phase 1 — Foundation

Goal:
Create a functioning task tracker with CRUD operations.

## Deliverables

- Database setup
- SQLAlchemy models
- Main window shell
- Task CRUD
- Todo CRUD
- Notes CRUD
- SQLite persistence

---

# Phase 2 — Operational Workflow

Goal:
Make the application usable daily.

## Deliverables

- Filters
- Search
- Calendar view
- Dashboard
- CSV export

---

# Phase 3 — Quality Improvements

Goal:
Improve usability and maintainability.

## Deliverables

- Validation cleanup
- UI polish
- Keyboard shortcuts
- Better task editing flow
- Settings persistence
- Error handling improvements

---

# Deferred Features List

These features may be reconsidered later ONLY after operational pain is proven:

- Tags
- Attachments
- Reminders
- Duplicate task
- Lightweight recurring tasks
- Board/Kanban view
- Time logging
- Import systems
- Notifications
- Templates

---

# Architectural Constraints for Cursor

Cursor should follow these rules strictly.

## DO NOT

- Create giant service layers unnecessarily.
- Introduce abstract factories.
- Introduce repository patterns without need.
- Build plugin systems.
- Build generic workflow engines.
- Build event buses.
- Build CQRS systems.
- Build microservice-style abstractions.
- Over-engineer settings systems.
- Create large inheritance hierarchies.

---

# Preferred Coding Style

## Prefer

- small focused files
- explicit logic
- readable SQLAlchemy models
- direct UI wiring
- simple service functions

## Avoid

- heavy indirection
- speculative abstractions
- unnecessary interfaces
- premature optimization

---

# Success Criteria for V1

V1 is successful if:

1. Tasks can be created quickly.
2. Work can be tracked reliably.
3. Deadlines are visible.
4. Todo progress is visible.
5. Notes are easy to add.
6. The application feels lightweight.
7. The codebase remains understandable.

---

# Final Principle

The application should evolve from real workflow pain.

Not from theoretical future requirements.

Every new feature should justify:
- its operational value
- its maintenance cost
- its architectural complexity
- its cognitive burden

Simplicity is a feature.