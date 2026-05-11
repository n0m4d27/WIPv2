"""Task detail panel: editable fields plus todos and notes."""

from __future__ import annotations

from datetime import date
from typing import Optional

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ...models import Task, TaskPriority, TaskStatus
from ...services.task_ops import TaskDraft
from ..widgets.note_list_widget import NoteListWidget
from ..widgets.todo_list_widget import TodoListWidget


def _to_qdate(value: Optional[date]) -> QDate:
    if value is None:
        return QDate.currentDate()
    return QDate(value.year, value.month, value.day)


def _from_qdate(widget: QDateEdit) -> Optional[date]:
    if not widget.isEnabled():
        return None
    qd = widget.date()
    return date(qd.year(), qd.month(), qd.day())


class TaskDetailPanel(QWidget):
    save_requested = Signal(int, TaskDraft)         # task_id, draft
    delete_requested = Signal(int)
    todo_add = Signal(int, str)
    todo_toggle = Signal(int, int, bool)
    todo_edit = Signal(int, int, str)
    todo_delete = Signal(int, int)
    todo_reorder = Signal(int, list)
    note_add = Signal(int, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._task: Optional[Task] = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(6)

        splitter = QSplitter(Qt.Horizontal, self)
        outer.addWidget(splitter, 1)

        # ------------------------------------------------- fields column
        fields_widget = QWidget(splitter)
        fields_layout = QVBoxLayout(fields_widget)
        fields_layout.setContentsMargins(0, 0, 0, 0)

        header_row = QHBoxLayout()
        self.number_label = QLineEdit(fields_widget)
        self.number_label.setReadOnly(True)
        self.number_label.setMaximumWidth(110)
        self.number_label.setPlaceholderText("(unsaved)")
        header_row.addWidget(self.number_label)

        self.title_edit = QLineEdit(fields_widget)
        self.title_edit.setPlaceholderText("Title (required)")
        header_row.addWidget(self.title_edit, 1)
        fields_layout.addLayout(header_row)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)
        form.setFormAlignment(Qt.AlignTop)

        self.status_combo = QComboBox(fields_widget)
        for status in TaskStatus:
            self.status_combo.addItem(status.value, status)
        form.addRow("Status", self.status_combo)

        self.priority_combo = QComboBox(fields_widget)
        for priority in TaskPriority:
            self.priority_combo.addItem(priority.value, priority)
        form.addRow("Priority", self.priority_combo)

        self.area_edit = QLineEdit(fields_widget)
        form.addRow("Area", self.area_edit)

        self.requestor_edit = QLineEdit(fields_widget)
        form.addRow("Requestor", self.requestor_edit)

        self.owner_edit = QLineEdit(fields_widget)
        form.addRow("Owner", self.owner_edit)

        self.received_edit = QDateEdit(fields_widget)
        self.received_edit.setCalendarPopup(True)
        self.received_edit.setDisplayFormat("yyyy-MM-dd")
        form.addRow("Received", self.received_edit)

        due_row = QHBoxLayout()
        self.due_enabled = QCheckBox("Has due date", fields_widget)
        self.due_edit = QDateEdit(fields_widget)
        self.due_edit.setCalendarPopup(True)
        self.due_edit.setDisplayFormat("yyyy-MM-dd")
        self.due_enabled.toggled.connect(self.due_edit.setEnabled)
        due_row.addWidget(self.due_enabled)
        due_row.addWidget(self.due_edit, 1)
        form.addRow("Due", due_row)

        closed_row = QHBoxLayout()
        self.closed_enabled = QCheckBox("Closed on", fields_widget)
        self.closed_edit = QDateEdit(fields_widget)
        self.closed_edit.setCalendarPopup(True)
        self.closed_edit.setDisplayFormat("yyyy-MM-dd")
        self.closed_enabled.toggled.connect(self.closed_edit.setEnabled)
        closed_row.addWidget(self.closed_enabled)
        closed_row.addWidget(self.closed_edit, 1)
        form.addRow("Closed", closed_row)

        fields_layout.addLayout(form)

        self.description_edit = QPlainTextEdit(fields_widget)
        self.description_edit.setPlaceholderText("Description…")
        fields_layout.addWidget(self.description_edit, 1)

        button_row = QHBoxLayout()
        self.save_button = QPushButton("Save", fields_widget)
        self.save_button.setDefault(True)
        self.save_button.clicked.connect(self._emit_save)
        self.delete_button = QPushButton("Delete", fields_widget)
        self.delete_button.clicked.connect(self._emit_delete)
        button_row.addWidget(self.save_button)
        button_row.addStretch(1)
        button_row.addWidget(self.delete_button)
        fields_layout.addLayout(button_row)

        splitter.addWidget(fields_widget)

        # ------------------------------------------------- todos / notes column
        side = QWidget(splitter)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(0, 0, 0, 0)

        todos_box = QGroupBox("Todos", side)
        todos_layout = QVBoxLayout(todos_box)
        todos_layout.setContentsMargins(6, 6, 6, 6)
        self.todo_widget = TodoListWidget(todos_box)
        todos_layout.addWidget(self.todo_widget)
        side_layout.addWidget(todos_box, 1)

        notes_box = QGroupBox("Notes", side)
        notes_layout = QVBoxLayout(notes_box)
        notes_layout.setContentsMargins(6, 6, 6, 6)
        self.note_widget = NoteListWidget(notes_box)
        notes_layout.addWidget(self.note_widget)
        side_layout.addWidget(notes_box, 1)

        splitter.addWidget(side)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        # signal wiring
        self.todo_widget.add_requested.connect(self._on_todo_add)
        self.todo_widget.toggle_requested.connect(self._on_todo_toggle)
        self.todo_widget.edit_requested.connect(self._on_todo_edit)
        self.todo_widget.delete_requested.connect(self._on_todo_delete)
        self.todo_widget.reorder_requested.connect(self._on_todo_reorder)
        self.note_widget.add_requested.connect(self._on_note_add)

        self.set_task(None)

    # ------------------------------------------------------------------

    def set_task(self, task: Optional[Task]) -> None:
        self._task = task
        enabled = task is not None
        for w in (
            self.title_edit,
            self.status_combo,
            self.priority_combo,
            self.area_edit,
            self.requestor_edit,
            self.owner_edit,
            self.received_edit,
            self.due_enabled,
            self.due_edit,
            self.closed_enabled,
            self.closed_edit,
            self.description_edit,
            self.save_button,
            self.delete_button,
        ):
            w.setEnabled(enabled)

        if task is None:
            self.number_label.setText("")
            self.title_edit.clear()
            self.status_combo.setCurrentIndex(0)
            self.priority_combo.setCurrentIndex(2)
            self.area_edit.clear()
            self.requestor_edit.clear()
            self.owner_edit.clear()
            self.received_edit.setDate(QDate.currentDate())
            self.due_enabled.setChecked(False)
            self.due_edit.setEnabled(False)
            self.due_edit.setDate(QDate.currentDate())
            self.closed_enabled.setChecked(False)
            self.closed_edit.setEnabled(False)
            self.closed_edit.setDate(QDate.currentDate())
            self.description_edit.clear()
        else:
            self.number_label.setText(task.task_number)
            self.title_edit.setText(task.title)
            self.status_combo.setCurrentIndex(self.status_combo.findData(task.status))
            self.priority_combo.setCurrentIndex(self.priority_combo.findData(task.priority))
            self.area_edit.setText(task.area)
            self.requestor_edit.setText(task.requestor)
            self.owner_edit.setText(task.owner)
            self.received_edit.setDate(_to_qdate(task.received_date))

            has_due = task.due_date is not None
            self.due_enabled.setChecked(has_due)
            self.due_edit.setEnabled(has_due)
            self.due_edit.setDate(_to_qdate(task.due_date))

            has_closed = task.closed_date is not None
            self.closed_enabled.setChecked(has_closed)
            self.closed_edit.setEnabled(has_closed)
            self.closed_edit.setDate(_to_qdate(task.closed_date))

            self.description_edit.setPlainText(task.description)

        self.todo_widget.set_task(task)
        self.note_widget.set_task(task)

    def current_draft(self) -> TaskDraft:
        return TaskDraft(
            title=self.title_edit.text(),
            description=self.description_edit.toPlainText(),
            status=self.status_combo.currentData(),
            priority=self.priority_combo.currentData(),
            area=self.area_edit.text(),
            requestor=self.requestor_edit.text(),
            owner=self.owner_edit.text(),
            received_date=_from_qdate(self.received_edit) or date.today(),
            due_date=_from_qdate(self.due_edit) if self.due_enabled.isChecked() else None,
            closed_date=_from_qdate(self.closed_edit) if self.closed_enabled.isChecked() else None,
        )

    def focus_title(self) -> None:
        self.title_edit.setFocus()
        self.title_edit.selectAll()

    # ------------------------------------------------------------------

    def _emit_save(self) -> None:
        if self._task is None:
            return
        self.save_requested.emit(self._task.id, self.current_draft())

    def _emit_delete(self) -> None:
        if self._task is None:
            return
        self.delete_requested.emit(self._task.id)

    def _require_task(self) -> Optional[int]:
        return self._task.id if self._task is not None else None

    def _on_todo_add(self, text: str) -> None:
        tid = self._require_task()
        if tid is not None:
            self.todo_add.emit(tid, text)

    def _on_todo_toggle(self, todo_id: int, completed: bool) -> None:
        tid = self._require_task()
        if tid is not None:
            self.todo_toggle.emit(tid, todo_id, completed)

    def _on_todo_edit(self, todo_id: int, text: str) -> None:
        tid = self._require_task()
        if tid is not None:
            self.todo_edit.emit(tid, todo_id, text)

    def _on_todo_delete(self, todo_id: int) -> None:
        tid = self._require_task()
        if tid is not None:
            self.todo_delete.emit(tid, todo_id)

    def _on_todo_reorder(self, ordered_ids: list) -> None:
        tid = self._require_task()
        if tid is not None:
            self.todo_reorder.emit(tid, list(ordered_ids))

    def _on_note_add(self, text: str) -> None:
        tid = self._require_task()
        if tid is not None:
            self.note_add.emit(tid, text)
