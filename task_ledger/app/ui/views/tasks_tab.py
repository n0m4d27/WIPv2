"""Tasks tab: filter sidebar + task list + detail panel."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QSplitter, QVBoxLayout, QWidget

from ...services.task_queries import TaskFilter
from ..widgets.filter_sidebar import FilterSidebar
from ..widgets.task_table import TaskTableView
from .task_detail_panel import TaskDetailPanel


class TasksTab(QWidget):
    filters_changed = Signal()
    task_selected = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        horizontal = QSplitter(Qt.Horizontal, self)
        layout.addWidget(horizontal, 1)

        self.sidebar = FilterSidebar(horizontal)
        horizontal.addWidget(self.sidebar)

        right = QSplitter(Qt.Vertical, horizontal)
        self.table = TaskTableView(right)
        self.detail = TaskDetailPanel(right)
        right.addWidget(self.table)
        right.addWidget(self.detail)
        right.setStretchFactor(0, 2)
        right.setStretchFactor(1, 3)
        horizontal.addWidget(right)

        horizontal.setStretchFactor(0, 1)
        horizontal.setStretchFactor(1, 5)

        self.sidebar.filters_changed.connect(self.filters_changed.emit)
        self.table.task_selected.connect(self.task_selected.emit)

    def current_filter(self) -> TaskFilter:
        return self.sidebar.current_filter()
