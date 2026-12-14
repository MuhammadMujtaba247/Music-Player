# theme_manager.py

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtWidgets import QApplication

class ThemeManager:
    THEMES = {
        "iOS / Default": {
            "dark": {
                "bg": "#1c1c1e",
                "bg2": "#2c2c2e",
                "bg3": "#3a3a3c",
                "bg4": "#48484a",
                "cover_bg": "#2c2c2e",
                "text": "#ffffff",
                "text_secondary": "#8e8e93",
                "border": "#38383a",
                "accent": "#0a84ff",
                "accent_hover": "#409cff",
                "accent_text": "#ffffff",
                "button_bg": "#2c2c2e",
                "button_hover": "#3a3a3c",
                "button_pressed": "#48484a",
            },
            "light": {
                "bg": "#f2f2f7",
                "bg2": "#ffffff",
                "bg3": "#e5e5ea",
                "bg4": "#d1d1d6",
                "cover_bg": "#e5e5ea",
                "text": "#000000",
                "text_secondary": "#8e8e93",
                "border": "#c7c7cc",
                "accent": "#007aff",
                "accent_hover": "#3498db",
                "accent_text": "#ffffff",
                "button_bg": "#ffffff",
                "button_hover": "#e5e5ea",
                "button_pressed": "#d1d1d6",
            }
        },
        "Ocean": {
            "dark": {
                "bg": "#0d1b2a",
                "bg2": "#1b2a3a",
                "bg3": "#243b4a",
                "bg4": "#2d4a5a",
                "cover_bg": "#1b2a3a",
                "text": "#e0f0ff",
                "text_secondary": "#a0c0e0",
                "border": "#3a5a7a",
                "accent": "#00bcd4",
                "accent_hover": "#4dd0e1",
                "accent_text": "#0d1b2a",
                "button_bg": "#1b2a3a",
                "button_hover": "#2d4a5a",
                "button_pressed": "#3a5a7a",
            },
            "light": {
                "bg": "#e3f2fd",
                "bg2": "#ffffff",
                "bg3": "#d0e8f5",
                "bg4": "#b8ddf0",
                "cover_bg": "#d0e8f5",
                "text": "#0d1b2a",
                "text_secondary": "#1b3a5a",
                "border": "#80b0d0",
                "accent": "#0288d1",
                "accent_hover": "#03a9f4",
                "accent_text": "#ffffff",
                "button_bg": "#ffffff",
                "button_hover": "#d0e8f5",
                "button_pressed": "#b8ddf0",
            }
        },
        "Forest": {
            "dark": {
                "bg": "#1a3a1a",
                "bg2": "#244a24",
                "bg3": "#2e5a2e",
                "bg4": "#3a6a3a",
                "cover_bg": "#244a24",
                "text": "#e0f0e0",
                "text_secondary": "#a0c0a0",
                "border": "#4a7a4a",
                "accent": "#4caf50",
                "accent_hover": "#66bb6a",
                "accent_text": "#1a3a1a",
                "button_bg": "#244a24",
                "button_hover": "#2e5a2e",
                "button_pressed": "#3a6a3a",
            },
            "light": {
                "bg": "#e8f5e9",
                "bg2": "#ffffff",
                "bg3": "#d0ecd0",
                "bg4": "#b8e0b8",
                "cover_bg": "#d0ecd0",
                "text": "#1a3a1a",
                "text_secondary": "#2a5a2a",
                "border": "#80b080",
                "accent": "#388e3c",
                "accent_hover": "#43a047",
                "accent_text": "#ffffff",
                "button_bg": "#ffffff",
                "button_hover": "#d0ecd0",
                "button_pressed": "#b8e0b8",
            }
        },
        "Sunset": {
            "dark": {
                "bg": "#2a1a0a",
                "bg2": "#3a2a1a",
                "bg3": "#4a3a2a",
                "bg4": "#5a4a3a",
                "cover_bg": "#3a2a1a",
                "text": "#f0e0d0",
                "text_secondary": "#c0a090",
                "border": "#6a5a4a",
                "accent": "#ff9800",
                "accent_hover": "#ffb74d",
                "accent_text": "#2a1a0a",
                "button_bg": "#3a2a1a",
                "button_hover": "#4a3a2a",
                "button_pressed": "#5a4a3a",
            },
            "light": {
                "bg": "#fff3e0",
                "bg2": "#ffffff",
                "bg3": "#f5e0c0",
                "bg4": "#f0d0b0",
                "cover_bg": "#f5e0c0",
                "text": "#2a1a0a",
                "text_secondary": "#5a3a2a",
                "border": "#c0a090",
                "accent": "#e65100",
                "accent_hover": "#f57c00",
                "accent_text": "#ffffff",
                "button_bg": "#ffffff",
                "button_hover": "#f5e0c0",
                "button_pressed": "#f0d0b0",
            }
        },
        "Lavender": {
            "dark": {
                "bg": "#1a0a2a",
                "bg2": "#2a1a3a",
                "bg3": "#3a2a4a",
                "bg4": "#4a3a5a",
                "cover_bg": "#2a1a3a",
                "text": "#e0d0f0",
                "text_secondary": "#a090c0",
                "border": "#5a4a6a",
                "accent": "#9c27b0",
                "accent_hover": "#ab47bc",
                "accent_text": "#ffffff",
                "button_bg": "#2a1a3a",
                "button_hover": "#3a2a4a",
                "button_pressed": "#4a3a5a",
            },
            "light": {
                "bg": "#f3e5f5",
                "bg2": "#ffffff",
                "bg3": "#e0d0e8",
                "bg4": "#d0b8e0",
                "cover_bg": "#e0d0e8",
                "text": "#1a0a2a",
                "text_secondary": "#3a2a4a",
                "border": "#a080b0",
                "accent": "#7b1fa2",
                "accent_hover": "#8e24aa",
                "accent_text": "#ffffff",
                "button_bg": "#ffffff",
                "button_hover": "#e0d0e8",
                "button_pressed": "#d0b8e0",
            }
        },
        "Monochrome": {
            "dark": {
                "bg": "#000000",
                "bg2": "#111111",
                "bg3": "#222222",
                "bg4": "#333333",
                "cover_bg": "#1a1a1a",
                "text": "#ffffff",
                "text_secondary": "#aaaaaa",
                "border": "#555555",
                "accent": "#ffffff",
                "accent_hover": "#dddddd",
                "accent_text": "#000000",
                "button_bg": "#222222",
                "button_hover": "#333333",
                "button_pressed": "#444444",
            },
            "light": {
                "bg": "#ffffff",
                "bg2": "#f5f5f5",
                "bg3": "#e8e8e8",
                "bg4": "#cccccc",
                "cover_bg": "#e8e8e8",
                "text": "#000000",
                "text_secondary": "#444444",
                "border": "#aaaaaa",
                "accent": "#000000",
                "accent_hover": "#333333",
                "accent_text": "#ffffff",
                "button_bg": "#f5f5f5",
                "button_hover": "#e8e8e8",
                "button_pressed": "#cccccc",
            }
        }
    }

    def __init__(self):
        self.settings = QSettings("MyMusicPlayer", "Settings")
        self.theme_name = self.settings.value("theme_name", "iOS / Default")
        self.mode = self.settings.value("mode", "Dark")
        self.current_palette = None
        self.update_palette()

    def update_palette(self):
        if self.mode == "System":
            try:
                color_scheme = QApplication.styleHints().colorScheme()
                effective_mode = "dark" if color_scheme == Qt.ColorScheme.Dark else "light"
            except AttributeError:
                effective_mode = "dark"
        else:
            effective_mode = self.mode.lower()

        theme_data = self.THEMES.get(self.theme_name, self.THEMES["iOS / Default"])
        self.current_palette = theme_data.get(effective_mode, theme_data["dark"])
        return self.current_palette

    def set_theme(self, theme_name):
        self.theme_name = theme_name
        self.settings.setValue("theme_name", theme_name)
        self.update_palette()

    def set_mode(self, mode):
        self.mode = mode
        self.settings.setValue("mode", mode)
        self.update_palette()

    def get_stylesheet(self):
        p = self.update_palette()
        return f"""
            QWidget#mainContainer {{
                background-color: {p['bg']};
                border-radius: 16px;
                border: 1px solid {p['border']};
            }}
            QWidget {{
                color: {p['text']};
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }}
            QLabel {{
                color: {p['text']};
            }}
            QPushButton {{
                background-color: {p['button_bg']};
                color: {p['text']};
                border: 1px solid {p['border']};
                border-radius: 8px;
            }}
            QPushButton:hover {{
                background-color: {p['button_hover']};
            }}
            QPushButton:pressed {{
                background-color: {p['button_pressed']};
            }}
            QPushButton#accentButton {{
                background-color: {p['accent']};
                color: {p['accent_text']};
                border: none;
                border-radius: 13px;
                font-weight: bold;
            }}
            QPushButton#accentButton:hover {{
                background-color: {p['accent_hover']};
            }}
            QPushButton#iconButton, QPushButton#headerButton {{
                background-color: transparent;
                border: none;
                color: {p['text']};
            }}
            QPushButton#iconButton:hover, QPushButton#headerButton:hover {{
                background-color: {p['button_hover']};
                border-radius: 6px;
            }}
            QSlider::groove:horizontal {{
                height: 4px;
                background: {p['bg4']};
                border-radius: 2px;
            }}
            QSlider::sub-page:horizontal {{
                background: {p['accent']};
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {p['text']};
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }}
            QSlider::groove:vertical {{
                width: 4px;
                background: {p['bg4']};
                border-radius: 2px;
            }}
            QSlider::sub-page:vertical {{
                background: {p['bg4']};
                border-radius: 2px;
            }}
            QSlider::add-page:vertical {{
                background: {p['accent']};
                border-radius: 2px;
            }}
            QSlider::handle:vertical {{
                background: {p['text']};
                width: 12px;
                height: 12px;
                margin: 0 -4px;
                border-radius: 6px;
            }}
            QListWidget {{
                background-color: {p['bg2']};
                border: 1px solid {p['border']};
                border-radius: 12px;
                padding: 4px;
                alternate-background-color: {p['bg3']};
            }}
            QListWidget::item {{
                padding: 6px 10px;
                border-radius: 6px;
                color: {p['text']};
            }}
            QListWidget::item:selected {{
                background-color: {p['accent']};
                color: {p['accent_text']};
            }}
            QListWidget::item:hover:!selected {{
                background-color: {p['button_hover']};
            }}
            QMenu {{
                background-color: {p['bg2']};
                color: {p['text']};
                border: 1px solid {p['border']};
                border-radius: 8px;
                padding: 4px;
            }}
            QMenu::item {{
                padding: 6px 16px;
                border-radius: 4px;
            }}
            QMenu::item:selected {{
                background-color: {p['accent']};
                color: {p['accent_text']};
            }}
            QDialog {{
                background-color: {p['bg']};
                color: {p['text']};
            }}
            QComboBox, QLineEdit {{
                background-color: {p['bg2']};
                color: {p['text']};
                border: 1px solid {p['border']};
                border-radius: 6px;
                padding: 5px;
            }}
            QDialog#volPopup {{
                background-color: {p['bg2']};
                border: 1px solid {p['border']};
                border-radius: 12px;
            }}
        """