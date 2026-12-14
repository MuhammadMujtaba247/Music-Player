# settings_dialog.py

from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QDialogButtonBox
from theme_manager import ThemeManager

class SettingsDialog(QDialog):
    def __init__(self, theme_manager, parent=None):
        super().__init__(parent)
        self.theme_manager = theme_manager
        self.setWindowTitle("Settings")
        self.setFixedSize(320, 180)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Theme selection
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("Color Theme:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(ThemeManager.THEMES.keys()))
        self.theme_combo.setCurrentText(theme_manager.theme_name)
        theme_layout.addWidget(self.theme_combo)
        layout.addLayout(theme_layout)

        # Light / Dark / System mode
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("Appearance Mode:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Dark", "Light", "System"])
        self.mode_combo.setCurrentText(theme_manager.mode)
        mode_layout.addWidget(self.mode_combo)
        layout.addLayout(mode_layout)

        layout.addStretch()

        # Dialog Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def accept(self):
        new_theme = self.theme_combo.currentText()
        new_mode = self.mode_combo.currentText()
        self.theme_manager.set_theme(new_theme)
        self.theme_manager.set_mode(new_mode)
        super().accept()