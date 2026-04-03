"""SettingsDialog — API key and application preferences."""

from __future__ import annotations

import os

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)


class SettingsDialog(QDialog):
    """Dialog for configuring API keys and application preferences."""

    def __init__(self, parent: object = None) -> None:
        super().__init__(parent)  # type: ignore[arg-type]
        self.setWindowTitle("Settings")
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._api_key_edit = QLineEdit()
        self._api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self._api_key_edit.setText(os.environ.get("OPENAI_API_KEY", ""))
        self._api_key_edit.setPlaceholderText("sk-…")
        form.addRow("OpenAI API Key:", self._api_key_edit)

        self._model_edit = QLineEdit()
        self._model_edit.setText(os.environ.get("MODEL_NAME", "gpt-4.1"))
        form.addRow("Model name:", self._model_edit)

        layout.addLayout(form)

        note = QLabel(
            "Note: settings are stored in environment variables for this session only.\n"
            "Add them to a .env file for persistence."
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._apply)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _apply(self) -> None:
        """Apply settings to the current process environment."""
        key = self._api_key_edit.text().strip()
        model = self._model_edit.text().strip()
        if key:
            os.environ["OPENAI_API_KEY"] = key
        if model:
            os.environ["MODEL_NAME"] = model
