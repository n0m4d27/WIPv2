"""Filter sidebar: status, priority, area, due today, overdue, search."""

from __future__ import annotations

from typing import Iterable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QGroupBox,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...models import TaskPriority, TaskStatus
from ...services.task_queries import TaskFilter


class FilterSidebar(QWidget):
    filters_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("FilterSidebar")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        self.search_edit = QLineEdit(self)
        self.search_edit.setPlaceholderText("Search…  (Ctrl+F)")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._emit)
        layout.addWidget(self.search_edit)

        self._status_box, self.status_list = self._make_list("Status")
        for status in TaskStatus:
            item = QListWidgetItem(status.value)
            item.setData(Qt.UserRole, status)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            self.status_list.addItem(item)
        layout.addWidget(self._status_box)

        self._priority_box, self.priority_list = self._make_list("Priority")
        for priority in TaskPriority:
            item = QListWidgetItem(priority.value)
            item.setData(Qt.UserRole, priority)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            self.priority_list.addItem(item)
        layout.addWidget(self._priority_box)

        self._area_box, self.area_list = self._make_list("Area")
        layout.addWidget(self._area_box)

        quick_box = QGroupBox("Quick", self)
        quick_layout = QVBoxLayout(quick_box)
        self.due_today_chk = QCheckBox("Due Today", quick_box)
        self.overdue_chk = QCheckBox("Overdue", quick_box)
        self.due_today_chk.stateChanged.connect(self._emit)
        self.overdue_chk.stateChanged.connect(self._emit)
        quick_layout.addWidget(self.due_today_chk)
        quick_layout.addWidget(self.overdue_chk)
        layout.addWidget(quick_box)

        self.clear_button = QPushButton("Clear Filters", self)
        self.clear_button.clicked.connect(self.clear_filters)
        layout.addWidget(self.clear_button)

        layout.addStretch(1)

        for lst in (self.status_list, self.priority_list, self.area_list):
            lst.itemChanged.connect(self._emit)

    # ------------------------------------------------------------------

    def _make_list(self, title: str) -> tuple[QGroupBox, QListWidget]:
        box = QGroupBox(title, self)
        inner = QVBoxLayout(box)
        inner.setContentsMargins(6, 6, 6, 6)
        widget = QListWidget(box)
        widget.setSelectionMode(QListWidget.NoSelection)
        widget.setUniformItemSizes(True)
        widget.setMaximumHeight(140)
        inner.addWidget(widget)
        return box, widget

    def _emit(self, *_args) -> None:
        self.filters_changed.emit()

    # ------------------------------------------------------------------

    def set_areas(self, areas: Iterable[str]) -> None:
        """Refresh area choices, preserving any that remain checked."""
        previously_checked = {
            self.area_list.item(i).text()
            for i in range(self.area_list.count())
            if self.area_list.item(i).checkState() == Qt.Checked
        }
        self.area_list.blockSignals(True)
        self.area_list.clear()
        for area in areas:
            item = QListWidgetItem(area)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if area in previously_checked else Qt.Unchecked)
            self.area_list.addItem(item)
        self.area_list.blockSignals(False)

    def current_filter(self) -> TaskFilter:
        statuses = [
            self.status_list.item(i).data(Qt.UserRole)
            for i in range(self.status_list.count())
            if self.status_list.item(i).checkState() == Qt.Checked
        ]
        priorities = [
            self.priority_list.item(i).data(Qt.UserRole)
            for i in range(self.priority_list.count())
            if self.priority_list.item(i).checkState() == Qt.Checked
        ]
        areas = [
            self.area_list.item(i).text()
            for i in range(self.area_list.count())
            if self.area_list.item(i).checkState() == Qt.Checked
        ]
        return TaskFilter(
            statuses=tuple(statuses),
            priorities=tuple(priorities),
            areas=tuple(areas),
            due_today=self.due_today_chk.isChecked(),
            overdue=self.overdue_chk.isChecked(),
            search=self.search_edit.text(),
        )

    def focus_search(self) -> None:
        self.search_edit.setFocus()
        self.search_edit.selectAll()

    def clear_filters(self) -> None:
        for lst in (self.status_list, self.priority_list, self.area_list):
            lst.blockSignals(True)
            for i in range(lst.count()):
                lst.item(i).setCheckState(Qt.Unchecked)
            lst.blockSignals(False)
        self.due_today_chk.setChecked(False)
        self.overdue_chk.setChecked(False)
        self.search_edit.clear()
        self._emit()
