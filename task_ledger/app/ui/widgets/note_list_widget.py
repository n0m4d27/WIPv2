"""Append-only note list for the task detail panel."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...models import Task
from ...utils.formatting import format_datetime


class NoteListWidget(QWidget):
    add_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)

        self.list_widget = QListWidget(self)
        self.list_widget.setWordWrap(True)
        outer.addWidget(self.list_widget, 1)

        self.editor = QPlainTextEdit(self)
        self.editor.setPlaceholderText("Add a note…  (Ctrl+Enter to save)")
        self.editor.setFixedHeight(72)
        outer.addWidget(self.editor)

        self.add_button = QPushButton("Append Note", self)
        self.add_button.clicked.connect(self._on_add)
        outer.addWidget(self.add_button)

        self._task: Optional[Task] = None
        self.set_task(None)

    # ------------------------------------------------------------------

    def set_task(self, task: Optional[Task]) -> None:
        self._task = task
        self.list_widget.clear()
        if task is not None:
            for note in sorted(task.notes, key=lambda n: n.created_at):
                stamp = format_datetime(note.created_at)
                preview = note.note_text.replace("\n", " ⏎ ")
                item = QListWidgetItem(f"[{stamp}]  {preview}")
                self.list_widget.addItem(item)
        enabled = task is not None
        self.editor.setEnabled(enabled)
        self.add_button.setEnabled(enabled)
        self.list_widget.setEnabled(enabled)

    def submit_via_shortcut(self) -> None:
        self._on_add()

    def _on_add(self) -> None:
        text = self.editor.toPlainText().strip()
        if not text:
            return
        self.editor.clear()
        self.add_requested.emit(text)
