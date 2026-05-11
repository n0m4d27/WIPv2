"""Inline todo checklist for the task detail panel."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...models import Task, Todo


class TodoListWidget(QWidget):
    """Lightweight checklist UI; emits intents and lets the parent persist."""

    add_requested = Signal(str)
    toggle_requested = Signal(int, bool)
    edit_requested = Signal(int, str)
    delete_requested = Signal(int)
    reorder_requested = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)

        self.list_widget = QListWidget(self)
        self.list_widget.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        self.list_widget.itemChanged.connect(self._on_item_changed)
        outer.addWidget(self.list_widget)

        row = QHBoxLayout()
        row.setSpacing(4)
        self.add_edit = QLineEdit(self)
        self.add_edit.setPlaceholderText("Add a todo and press Enter…")
        self.add_edit.returnPressed.connect(self._on_add)
        row.addWidget(self.add_edit, 1)

        self.add_button = QPushButton("Add", self)
        self.add_button.clicked.connect(self._on_add)
        row.addWidget(self.add_button)

        self.up_button = QPushButton("↑", self)
        self.up_button.setFixedWidth(28)
        self.up_button.clicked.connect(lambda: self._move(-1))
        row.addWidget(self.up_button)

        self.down_button = QPushButton("↓", self)
        self.down_button.setFixedWidth(28)
        self.down_button.clicked.connect(lambda: self._move(1))
        row.addWidget(self.down_button)

        self.delete_button = QPushButton("Delete", self)
        self.delete_button.clicked.connect(self._on_delete)
        row.addWidget(self.delete_button)

        outer.addLayout(row)

        self._suppress_changes = False
        self._task: Optional[Task] = None
        self.set_task(None)

    # ------------------------------------------------------------------

    def set_task(self, task: Optional[Task]) -> None:
        self._task = task
        self._suppress_changes = True
        self.list_widget.clear()
        if task is not None:
            for todo in sorted(task.todos, key=lambda t: t.sort_order):
                self._append_item(todo)
        self._suppress_changes = False
        enabled = task is not None
        for w in (
            self.list_widget,
            self.add_edit,
            self.add_button,
            self.up_button,
            self.down_button,
            self.delete_button,
        ):
            w.setEnabled(enabled)

    def _append_item(self, todo: Todo) -> None:
        item = QListWidgetItem(todo.text)
        item.setData(Qt.UserRole, todo.id)
        item.setFlags(
            item.flags()
            | Qt.ItemIsUserCheckable
            | Qt.ItemIsEditable
            | Qt.ItemIsSelectable
            | Qt.ItemIsEnabled
        )
        item.setCheckState(Qt.Checked if todo.completed else Qt.Unchecked)
        self.list_widget.addItem(item)

    # ------------------------------------------------------------------

    def _on_add(self) -> None:
        text = self.add_edit.text().strip()
        if not text:
            return
        self.add_edit.clear()
        self.add_requested.emit(text)

    def _on_delete(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        todo_id = item.data(Qt.UserRole)
        if isinstance(todo_id, int):
            self.delete_requested.emit(todo_id)

    def _on_item_changed(self, item: QListWidgetItem) -> None:
        if self._suppress_changes:
            return
        todo_id = item.data(Qt.UserRole)
        if not isinstance(todo_id, int):
            return
        # Distinguish check toggle vs text edit by comparing to the task model.
        current_text = item.text().strip()
        completed = item.checkState() == Qt.Checked

        if self._task is not None:
            original = next((t for t in self._task.todos if t.id == todo_id), None)
            if original is not None:
                if original.completed != completed:
                    self.toggle_requested.emit(todo_id, completed)
                if original.text != current_text and current_text:
                    self.edit_requested.emit(todo_id, current_text)

    def _move(self, delta: int) -> None:
        row = self.list_widget.currentRow()
        if row < 0:
            return
        new_row = row + delta
        if new_row < 0 or new_row >= self.list_widget.count():
            return
        self._suppress_changes = True
        item = self.list_widget.takeItem(row)
        self.list_widget.insertItem(new_row, item)
        self.list_widget.setCurrentRow(new_row)
        self._suppress_changes = False

        ordered_ids: list[int] = []
        for i in range(self.list_widget.count()):
            todo_id = self.list_widget.item(i).data(Qt.UserRole)
            if isinstance(todo_id, int):
                ordered_ids.append(todo_id)
        self.reorder_requested.emit(ordered_ids)
