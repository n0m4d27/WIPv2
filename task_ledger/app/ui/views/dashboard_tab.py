"""Minimal dashboard: overdue, due today, recently closed, open count."""

from __future__ import annotations

from typing import Iterable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...models import Task
from ...utils.formatting import format_date


class _TaskList(QGroupBox):
    activated = Signal(int)

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(title, parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        self.list_widget = QListWidget(self)
        self.list_widget.itemActivated.connect(self._on_activate)
        layout.addWidget(self.list_widget)

    def populate(self, tasks: Iterable[Task]) -> None:
        self.list_widget.clear()
        for task in tasks:
            due = format_date(task.due_date) or "—"
            closed = format_date(task.closed_date) or "—"
            label = f"{task.task_number}  {task.title}   due:{due}  closed:{closed}"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, task.id)
            self.list_widget.addItem(item)

    def _on_activate(self, item: QListWidgetItem) -> None:
        task_id = item.data(Qt.UserRole)
        if isinstance(task_id, int):
            self.activated.emit(task_id)


class DashboardTab(QWidget):
    task_activated = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)

        self.open_count_label = QLabel("Open tasks: 0", self)
        self.open_count_label.setStyleSheet("font-size: 16px; font-weight: 600;")
        outer.addWidget(self.open_count_label)

        grid = QGridLayout()
        outer.addLayout(grid, 1)

        self.overdue = _TaskList("Overdue", self)
        self.due_today = _TaskList("Due Today", self)
        self.recent = _TaskList("Recently Closed", self)

        grid.addWidget(self.overdue, 0, 0)
        grid.addWidget(self.due_today, 0, 1)
        grid.addWidget(self.recent, 1, 0, 1, 2)

        for box in (self.overdue, self.due_today, self.recent):
            box.activated.connect(self.task_activated.emit)

    def populate(
        self,
        *,
        overdue: Iterable[Task],
        due_today: Iterable[Task],
        recently_closed: Iterable[Task],
        open_count: int,
    ) -> None:
        self.open_count_label.setText(f"Open tasks: {open_count}")
        self.overdue.populate(overdue)
        self.due_today.populate(due_today)
        self.recent.populate(recently_closed)
