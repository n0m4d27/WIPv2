"""Entry point: `python -m task_ledger`."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .app.config.paths import ensure_dirs
from .app.database.init_db import initialize_database
from .app.ui.main_window import MainWindow


def main() -> int:
    ensure_dirs()
    initialize_database()

    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Task Ledger")
    app.setOrganizationName("task_ledger")

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
