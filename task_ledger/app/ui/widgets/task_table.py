"""Task list table view backed by an in-memory list of `Task` objects."""

from __future__ import annotations

from typing import Optional, Sequence

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal
from PySide6.QtWidgets import QHeaderView, QTableView, QWidget

from ...models import Task
from ...utils.formatting import format_date


class _TaskTableModel(QAbstractTableModel):
    HEADERS: tuple[str, ...] = (
        "Number",
        "Title",
        "Status",
        "Priority",
        "Area",
        "Owner",
        "Due",
        "Received",
    )

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._tasks: list[Task] = []

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: D401
        return 0 if parent.isValid() else len(self._tasks)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: D401
        return 0 if parent.isValid() else len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):  # noqa: D401
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return self.HEADERS[section]
        return section + 1

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):  # noqa: D401
        if not index.isValid():
            return None
        task = self._tasks[index.row()]
        if role == Qt.DisplayRole:
            col = index.column()
            if col == 0:
                return task.task_number
            if col == 1:
                return task.title
            if col == 2:
                return task.status.value
            if col == 3:
                return task.priority.value
            if col == 4:
                return task.area
            if col == 5:
                return task.owner
            if col == 6:
                return format_date(task.due_date)
            if col == 7:
                return format_date(task.received_date)
        if role == Qt.UserRole:
            return task.id
        if role == Qt.TextAlignmentRole and index.column() in (0, 3, 6, 7):
            return int(Qt.AlignVCenter | Qt.AlignLeft)
        return None

    # ------------------------------------------------------------------

    def set_tasks(self, tasks: Sequence[Task]) -> None:
        self.beginResetModel()
        self._tasks = list(tasks)
        self.endResetModel()

    def task_at(self, row: int) -> Optional[Task]:
        if 0 <= row < len(self._tasks):
            return self._tasks[row]
        return None

    def row_for_task_id(self, task_id: int) -> Optional[int]:
        for i, task in enumerate(self._tasks):
            if task.id == task_id:
                return i
        return None


class TaskTableView(QTableView):
    task_activated = Signal(int)
    task_selected = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._model = _TaskTableModel(self)
        self.setModel(self._model)

        self.setSelectionBehavior(QTableView.SelectRows)
        self.setSelectionMode(QTableView.SingleSelection)
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(False)
        self.setEditTriggers(QTableView.NoEditTriggers)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(False)
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        for col in range(2, len(_TaskTableModel.HEADERS)):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)

        self.doubleClicked.connect(self._on_double_clicked)
        self.selectionModel().currentRowChanged.connect(self._on_current_changed)

    # ------------------------------------------------------------------

    def set_tasks(self, tasks: Sequence[Task]) -> None:
        previous_id = self.current_task_id()
        self._model.set_tasks(tasks)
        if previous_id is not None:
            self.select_task(previous_id)

    def current_task_id(self) -> Optional[int]:
        index = self.currentIndex()
        if not index.isValid():
            return None
        task = self._model.task_at(index.row())
        return task.id if task else None

    def select_task(self, task_id: int) -> None:
        row = self._model.row_for_task_id(task_id)
        if row is None:
            return
        self.selectRow(row)

    # ------------------------------------------------------------------

    def _on_double_clicked(self, index: QModelIndex) -> None:
        task = self._model.task_at(index.row())
        if task is not None:
            self.task_activated.emit(task.id)

    def _on_current_changed(self, current: QModelIndex, _previous: QModelIndex) -> None:
        task = self._model.task_at(current.row()) if current.isValid() else None
        self.task_selected.emit(task.id if task else -1)
