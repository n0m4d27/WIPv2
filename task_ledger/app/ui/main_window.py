"""Application main window. Thin shell wiring tabs to services."""

from __future__ import annotations

from datetime import date
from typing import Optional

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QStatusBar,
    QTabWidget,
    QToolBar,
)

from ..config.paths import EXPORTS_DIR
from ..database.session import session_scope
from ..models import Task, TaskPriority, TaskStatus
from ..services import csv_export, task_ops
from ..services.task_ops import TaskDraft
from ..services.task_queries import (
    TaskFilter,
    distinct_areas,
    get_task,
    list_tasks,
    open_task_count,
    overdue_tasks,
    recently_closed_tasks,
    tasks_due_today,
    tasks_with_due_date_in_month,
)
from .views.calendar_tab import CalendarTab
from .views.dashboard_tab import DashboardTab
from .views.tasks_tab import TasksTab


SETTINGS_ORG = "task_ledger"
SETTINGS_APP = "task_ledger"


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Task Ledger")
        self.resize(1280, 800)

        self.tabs = QTabWidget(self)
        self.setCentralWidget(self.tabs)

        self.tasks_tab = TasksTab(self.tabs)
        self.calendar_tab = CalendarTab(self.tabs)
        self.dashboard_tab = DashboardTab(self.tabs)
        self.tabs.addTab(self.tasks_tab, "Tasks")
        self.tabs.addTab(self.calendar_tab, "Calendar")
        self.tabs.addTab(self.dashboard_tab, "Dashboard")

        self.setStatusBar(QStatusBar(self))

        self._build_toolbar()
        self._wire_signals()
        self._install_shortcuts()
        self._restore_settings()

        self._refresh_areas()
        self._refresh_task_list()
        self._refresh_calendar()
        self._refresh_dashboard()

    # ------------------------------------------------------------------ toolbar

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Main", self)
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self.action_new = QAction("New Task", self)
        self.action_new.setShortcut(QKeySequence("Ctrl+N"))
        self.action_new.triggered.connect(self._on_new_task)
        toolbar.addAction(self.action_new)

        self.action_delete = QAction("Delete Task", self)
        self.action_delete.setShortcut(QKeySequence("Ctrl+D"))
        self.action_delete.triggered.connect(self._on_delete_selected)
        toolbar.addAction(self.action_delete)

        toolbar.addSeparator()

        self.action_refresh = QAction("Refresh", self)
        self.action_refresh.setShortcut(QKeySequence("F5"))
        self.action_refresh.triggered.connect(self._refresh_all)
        toolbar.addAction(self.action_refresh)

        toolbar.addSeparator()

        self.action_export_filtered = QAction("Export Filtered CSV", self)
        self.action_export_filtered.triggered.connect(lambda: self._export_csv(all_tasks=False))
        toolbar.addAction(self.action_export_filtered)

        self.action_export_all = QAction("Export All CSV", self)
        self.action_export_all.triggered.connect(lambda: self._export_csv(all_tasks=True))
        toolbar.addAction(self.action_export_all)

    # ------------------------------------------------------------------ wiring

    def _wire_signals(self) -> None:
        self.tasks_tab.filters_changed.connect(self._refresh_task_list)
        self.tasks_tab.table.task_selected.connect(self._on_task_selected)

        detail = self.tasks_tab.detail
        detail.save_requested.connect(self._on_save_task)
        detail.delete_requested.connect(self._on_delete_task)
        detail.todo_add.connect(self._on_todo_add)
        detail.todo_toggle.connect(self._on_todo_toggle)
        detail.todo_edit.connect(self._on_todo_edit)
        detail.todo_delete.connect(self._on_todo_delete)
        detail.todo_reorder.connect(self._on_todo_reorder)
        detail.note_add.connect(self._on_note_add)

        self.calendar_tab.month_changed.connect(lambda _y, _m: self._refresh_calendar())
        self.calendar_tab.task_activated.connect(self._open_task_in_tasks_tab)
        self.dashboard_tab.task_activated.connect(self._open_task_in_tasks_tab)

        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _install_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self.tasks_tab.sidebar.focus_search)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self._submit_note_shortcut)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self._submit_note_shortcut)

    def _submit_note_shortcut(self) -> None:
        # Only fire when the note editor has focus.
        editor = self.tasks_tab.detail.note_widget.editor
        if editor.hasFocus():
            self.tasks_tab.detail.note_widget.submit_via_shortcut()

    # ------------------------------------------------------------------ refresh helpers

    def _refresh_all(self) -> None:
        self._refresh_areas()
        self._refresh_task_list()
        self._refresh_calendar()
        self._refresh_dashboard()

    def _refresh_areas(self) -> None:
        try:
            with session_scope() as session:
                areas = distinct_areas(session)
        except Exception as exc:
            self._report_error("Failed to load areas", exc)
            return
        self.tasks_tab.sidebar.set_areas(areas)

    def _refresh_task_list(self) -> None:
        flt = self.tasks_tab.current_filter()
        previous_id = self.tasks_tab.table.current_task_id()
        try:
            with session_scope() as session:
                tasks = list_tasks(session, flt)
                self.tasks_tab.table.set_tasks(tasks)
                if previous_id is not None:
                    self.tasks_tab.table.select_task(previous_id)
                else:
                    self.tasks_tab.detail.set_task(None)
        except Exception as exc:
            self._report_error("Failed to load tasks", exc)
            return
        self._update_status_bar(len(tasks), flt)

    def _refresh_calendar(self) -> None:
        year, month = self.calendar_tab.current_year_month()
        try:
            with session_scope() as session:
                tasks = tasks_with_due_date_in_month(session, year, month)
        except Exception as exc:
            self._report_error("Failed to load calendar", exc)
            return
        self.calendar_tab.set_month_tasks(tasks)

    def _refresh_dashboard(self) -> None:
        try:
            with session_scope() as session:
                overdue = overdue_tasks(session)
                today = tasks_due_today(session)
                recent = recently_closed_tasks(session)
                count = open_task_count(session)
        except Exception as exc:
            self._report_error("Failed to load dashboard", exc)
            return
        self.dashboard_tab.populate(
            overdue=overdue,
            due_today=today,
            recently_closed=recent,
            open_count=count,
        )

    def _update_status_bar(self, count: int, flt: TaskFilter) -> None:
        suffix = " (filtered)" if not flt.is_empty() else ""
        self.statusBar().showMessage(f"{count} task(s){suffix}")

    # ------------------------------------------------------------------ task ops

    def _on_task_selected(self, task_id: int) -> None:
        if task_id < 0:
            self.tasks_tab.detail.set_task(None)
            return
        try:
            with session_scope() as session:
                task = get_task(session, task_id)
                self.tasks_tab.detail.set_task(task)
        except Exception as exc:
            self._report_error("Failed to load task", exc)

    def _on_new_task(self) -> None:
        draft = TaskDraft(
            title="New Task",
            status=TaskStatus.OPEN,
            priority=TaskPriority.P3,
            received_date=date.today(),
        )
        try:
            with session_scope() as session:
                task = task_ops.create_task(session, draft)
                new_id = task.id
        except Exception as exc:
            self._report_error("Failed to create task", exc)
            return
        self._refresh_areas()
        self._refresh_task_list()
        self._refresh_calendar()
        self._refresh_dashboard()
        self.tabs.setCurrentWidget(self.tasks_tab)
        self.tasks_tab.table.select_task(new_id)
        self.tasks_tab.detail.focus_title()

    def _on_save_task(self, task_id: int, draft: TaskDraft) -> None:
        if not draft.title.strip():
            QMessageBox.warning(self, "Title required", "A task title is required.")
            return
        try:
            with session_scope() as session:
                task = get_task(session, task_id)
                if task is None:
                    raise RuntimeError(f"Task {task_id} not found.")
                task_ops.update_task(session, task, draft)
        except Exception as exc:
            self._report_error("Failed to save task", exc)
            return
        self.statusBar().showMessage("Saved.", 2000)
        self._refresh_areas()
        self._refresh_task_list()
        self._refresh_calendar()
        self._refresh_dashboard()
        self.tasks_tab.table.select_task(task_id)

    def _on_delete_selected(self) -> None:
        task_id = self.tasks_tab.table.current_task_id()
        if task_id is None:
            return
        self._on_delete_task(task_id)

    def _on_delete_task(self, task_id: int) -> None:
        confirm = QMessageBox.question(
            self,
            "Delete task",
            "Delete the selected task and all its todos and notes?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        try:
            with session_scope() as session:
                task = get_task(session, task_id)
                if task is not None:
                    task_ops.delete_task(session, task)
        except Exception as exc:
            self._report_error("Failed to delete task", exc)
            return
        self._refresh_areas()
        self._refresh_task_list()
        self._refresh_calendar()
        self._refresh_dashboard()

    # ------------------------------------------------------------------ todos / notes

    def _with_task(self, task_id: int, fn) -> None:
        try:
            with session_scope() as session:
                task = get_task(session, task_id)
                if task is None:
                    raise RuntimeError(f"Task {task_id} not found.")
                fn(session, task)
        except Exception as exc:
            self._report_error("Operation failed", exc)
            return
        # Refresh detail to reflect new ids / state.
        self._on_task_selected(task_id)

    def _on_todo_add(self, task_id: int, text: str) -> None:
        self._with_task(task_id, lambda s, t: task_ops.add_todo(s, t, text))

    def _on_todo_toggle(self, task_id: int, todo_id: int, completed: bool) -> None:
        def op(session, task):
            todo = next((x for x in task.todos if x.id == todo_id), None)
            if todo is not None:
                task_ops.update_todo(session, todo, completed=completed)
        self._with_task(task_id, op)

    def _on_todo_edit(self, task_id: int, todo_id: int, text: str) -> None:
        def op(session, task):
            todo = next((x for x in task.todos if x.id == todo_id), None)
            if todo is not None:
                task_ops.update_todo(session, todo, text=text)
        self._with_task(task_id, op)

    def _on_todo_delete(self, task_id: int, todo_id: int) -> None:
        def op(session, task):
            todo = next((x for x in task.todos if x.id == todo_id), None)
            if todo is not None:
                task_ops.delete_todo(session, todo)
        self._with_task(task_id, op)

    def _on_todo_reorder(self, task_id: int, ordered_ids: list) -> None:
        ids = [int(i) for i in ordered_ids]
        self._with_task(task_id, lambda s, t: task_ops.reorder_todos(s, t, ids))

    def _on_note_add(self, task_id: int, text: str) -> None:
        self._with_task(task_id, lambda s, t: task_ops.add_note(s, t, text))

    # ------------------------------------------------------------------ csv

    def _export_csv(self, *, all_tasks: bool) -> None:
        default_dir = self._settings_value("last_export_dir", str(EXPORTS_DIR))
        flt = TaskFilter() if all_tasks else self.tasks_tab.current_filter()
        try:
            with session_scope() as session:
                tasks = list_tasks(session, flt)
        except Exception as exc:
            self._report_error("Failed to gather tasks", exc)
            return
        if not tasks:
            QMessageBox.information(self, "Export CSV", "No tasks to export.")
            return

        default_name = "tasks_all.csv" if all_tasks else "tasks_filtered.csv"
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export tasks",
            f"{default_dir}/{default_name}",
            "CSV files (*.csv)",
        )
        if not path:
            return

        try:
            from pathlib import Path
            written = csv_export.export_tasks_to_csv(tasks, Path(path))
        except Exception as exc:
            self._report_error("Export failed", exc)
            return
        self._set_settings_value("last_export_dir", str(written.parent))
        self.statusBar().showMessage(f"Exported {len(tasks)} task(s) to {written}", 5000)

    # ------------------------------------------------------------------ misc

    def _on_tab_changed(self, index: int) -> None:
        widget = self.tabs.widget(index)
        if widget is self.calendar_tab:
            self._refresh_calendar()
        elif widget is self.dashboard_tab:
            self._refresh_dashboard()

    def _open_task_in_tasks_tab(self, task_id: int) -> None:
        self.tabs.setCurrentWidget(self.tasks_tab)
        self.tasks_tab.table.select_task(task_id)
        self.tasks_tab.detail.focus_title()

    def _report_error(self, message: str, exc: Exception) -> None:
        QMessageBox.critical(self, message, f"{message}:\n\n{exc}")

    # ------------------------------------------------------------------ settings

    def _settings(self) -> QSettings:
        return QSettings(SETTINGS_ORG, SETTINGS_APP)

    def _settings_value(self, key: str, default: str) -> str:
        return str(self._settings().value(key, default))

    def _set_settings_value(self, key: str, value: str) -> None:
        self._settings().setValue(key, value)

    def _restore_settings(self) -> None:
        settings = self._settings()
        geometry = settings.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        state = settings.value("window/state")
        if state is not None:
            self.restoreState(state)

    def _save_settings(self) -> None:
        settings = self._settings()
        settings.setValue("window/geometry", self.saveGeometry())
        settings.setValue("window/state", self.saveState())

    def closeEvent(self, event) -> None:  # noqa: D401
        self._save_settings()
        super().closeEvent(event)
