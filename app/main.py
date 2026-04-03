"""Application entry point."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.ui.windows.main_window import MainWindow


def main() -> None:
    """Launch the Sketch2Plan AI desktop application."""
    app = QApplication(sys.argv)
    app.setApplicationName("Sketch2Plan AI")
    app.setOrganizationName("Sketch2Plan")
    app.setOrganizationDomain("sketch2plan.local")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
