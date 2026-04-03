"""ExportDialog — format and output path selection."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)


class ExportDialog(QDialog):
    """Dialog for choosing export format and output path.

    Usage:
        dialog = ExportDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            fmt, path, scale = dialog.get_result()
    """

    _FORMATS = ["dxf", "svg", "pdf", "json"]
    _EXTENSIONS = {"dxf": "DXF Files (*.dxf)", "svg": "SVG Files (*.svg)",
                   "pdf": "PDF Files (*.pdf)", "json": "JSON Files (*.json)"}

    def __init__(self, parent: object = None) -> None:
        super().__init__(parent)  # type: ignore[arg-type]
        self.setWindowTitle("Export Plan")
        self.setMinimumWidth(450)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._format_combo = QComboBox()
        self._format_combo.addItems(self._FORMATS)
        form.addRow("Format:", self._format_combo)

        self._path_edit = QLineEdit()
        self._path_edit.setPlaceholderText("Output file path…")
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self._browse)

        path_row_widget = QLabel()
        form.addRow("Output path:", self._path_edit)
        form.addRow("", browse_btn)

        self._scale_edit = QLineEdit("1:100")
        form.addRow("Scale label:", self._scale_edit)

        layout.addLayout(form)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)
        layout.addWidget(self._buttons)

    def _browse(self) -> None:
        fmt = self._format_combo.currentText()
        file_filter = self._EXTENSIONS.get(fmt, "All Files (*)")
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Plan", "", file_filter  # type: ignore[arg-type]
        )
        if path:
            self._path_edit.setText(path)

    def get_result(self) -> tuple[str, Path, str] | None:
        """Return (format, output_path, scale_label) or None if path is empty."""
        path_str = self._path_edit.text().strip()
        if not path_str:
            return None
        return (
            self._format_combo.currentText(),
            Path(path_str),
            self._scale_edit.text().strip() or "1:100",
        )
