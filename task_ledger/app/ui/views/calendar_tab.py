"""Monthly calendar view of tasks by due date."""

from __future__ import annotations

from datetime import date
from typing import Iterable

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QTextCharFormat
from PySide6.QtWidgets import (
    QCalendarWidget,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ...models import Task
from ...utils.formatting import format_date


def _to_pydate(qd: QDate) -> date:
    return date(qd.year(), qd.month(), qd.day())


def _to_qdate(d: date) -> QDate:
    return QDate(d.year, d.month, d.day)


class CalendarTab(QWidget):
    month_changed = Signal(int, int)         # year, month
    date_selected = Signal(object)            # date
    task_activated = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)

        splitter = QSplitter(Qt.Horizontal, self)
        outer.addWidget(splitter, 1)

        cal_wrap = QWidget(splitter)
        cal_layout = QVBoxLayout(cal_wrap)
        cal_layout.setContentsMargins(0, 0, 0, 0)
        self.calendar = QCalendarWidget(cal_wrap)
        self.calendar.setGridVisible(True)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.calendar.setNavigationBarVisible(True)
        cal_layout.addWidget(self.calendar)
        splitter.addWidget(cal_wrap)

        side = QWidget(splitter)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(0, 0, 0, 0)
        self.header_label = QLabel("Select a date", side)
        side_layout.addWidget(self.header_label)
        self.task_list = QListWidget(side)
        self.task_list.itemActivated.connect(self._on_activate)
        side_layout.addWidget(self.task_list, 1)
        splitter.addWidget(side)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        self._highlight_format = QTextCharFormat()
        self._highlight_format.setFontWeight(75)
        self._highlight_format.setForeground(QBrush(QColor("#1f6feb")))
        self._highlighted: list[QDate] = []
        self._tasks_by_date: dict[date, list[Task]] = {}

        self.calendar.currentPageChanged.connect(self._on_page_changed)
        self.calendar.clicked.connect(self._on_clicked)
        self.calendar.activated.connect(self._on_clicked)

    # ------------------------------------------------------------------

    def current_year_month(self) -> tuple[int, int]:
        return self.calendar.yearShown(), self.calendar.monthShown()

    def set_month_tasks(self, tasks: Iterable[Task]) -> None:
        """Group tasks by due date and highlight those dates."""
        self._clear_highlights()
        self._tasks_by_date.clear()
        for task in tasks:
            if task.due_date is None:
                continue
            self._tasks_by_date.setdefault(task.due_date, []).append(task)

        for d in self._tasks_by_date:
            qd = _to_qdate(d)
            self.calendar.setDateTextFormat(qd, self._highlight_format)
            self._highlighted.append(qd)

        # Repopulate the side list for the currently selected date if any.
        self._refresh_side_for(_to_pydate(self.calendar.selectedDate()))

    def _clear_highlights(self) -> None:
        blank = QTextCharFormat()
        for qd in self._highlighted:
            self.calendar.setDateTextFormat(qd, blank)
        self._highlighted.clear()

    def _refresh_side_for(self, d: date) -> None:
        self.task_list.clear()
        tasks = self._tasks_by_date.get(d, [])
        if not tasks:
            self.header_label.setText(f"{format_date(d)} — no tasks due")
            return
        self.header_label.setText(f"{format_date(d)} — {len(tasks)} task(s)")
        for task in tasks:
            item = QListWidgetItem(f"{task.task_number}  {task.title}  ({task.status.value})")
            item.setData(Qt.UserRole, task.id)
            self.task_list.addItem(item)

    # ------------------------------------------------------------------

    def _on_page_changed(self, year: int, month: int) -> None:
        self.month_changed.emit(year, month)

    def _on_clicked(self, qd: QDate) -> None:
        d = _to_pydate(qd)
        self._refresh_side_for(d)
        self.date_selected.emit(d)

    def _on_activate(self, item: QListWidgetItem) -> None:
        task_id = item.data(Qt.UserRole)
        if isinstance(task_id, int):
            self.task_activated.emit(task_id)
