# metadata_dialog.py

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QLineEdit, QDialogButtonBox, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QPixmap, QDragEnterEvent, QDropEvent, QMouseEvent
from mutagen.id3 import ID3, TIT2, TPE1, TALB, APIC

class ClickableCoverLabel(QLabel):
    """Custom QLabel that acts as both a drag-and-drop target and a clickable file selector."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_dialog = parent
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(130, 130)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            "border: 2px dashed #8E8E93; border-radius: 8px; color: #8E8E93; font-size: 11px; background-color: rgba(255, 255, 255, 0.02);"
        )
        self.setText("Drag Cover Here\nor Click to Browse")
        self.setWordWrap(True)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton and self.parent_dialog:
            self.parent_dialog.browse_cover_image()

class EditMetadataDialog(QDialog):
    def __init__(self, file_path, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.setWindowTitle("Edit Metadata & Cover Art")
        self.setFixedSize(340, 430)
        self.setAcceptDrops(True)
        
        self.selected_cover_path = None
        self.cover_data = None

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 16)

        # Centered Clickable & Drop-capable Cover Art Box
        cover_layout = QVBoxLayout()
        self.cover_preview = ClickableCoverLabel(self)
        cover_layout.addWidget(self.cover_preview, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addLayout(cover_layout)

        # Text Fields
        layout.addWidget(QLabel("Track Title:"))
        self.title_input = QLineEdit()
        layout.addWidget(self.title_input)

        layout.addWidget(QLabel("Artist:"))
        self.artist_input = QLineEdit()
        layout.addWidget(self.artist_input)

        layout.addWidget(QLabel("Album:"))
        self.album_input = QLineEdit()
        layout.addWidget(self.album_input)

        self.load_metadata()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save_metadata)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                self.load_cover_from_path(file_path)

    def browse_cover_image(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Select Cover Image", "", "Image Files (*.png *.jpg *.jpeg *.webp)"
        )
        if file_name:
            self.load_cover_from_path(file_name)

    def load_cover_from_path(self, path):
        self.selected_cover_path = path
        with open(path, "rb") as f:
            self.cover_data = f.read()
        
        pixmap = QPixmap(path)
        self.cover_preview.setPixmap(
            pixmap.scaled(130, 130, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )

    def load_metadata(self):
        try:
            audio = ID3(self.file_path)
            self.title_input.setText(str(audio.get("TIT2", "")))
            self.artist_input.setText(str(audio.get("TPE1", "")))
            self.album_input.setText(str(audio.get("TALB", "")))

            for tag in audio.values():
                if isinstance(tag, APIC):
                    self.cover_data = tag.data
                    pixmap = QPixmap()
                    pixmap.loadFromData(self.cover_data)
                    self.cover_preview.setPixmap(
                        pixmap.scaled(130, 130, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    )
                    break
        except Exception:
            pass

    def save_metadata(self):
        try:
            try:
                audio = ID3(self.file_path)
            except Exception:
                audio = ID3()

            audio["TIT2"] = TIT2(encoding=3, text=self.title_input.text())
            audio["TPE1"] = TPE1(encoding=3, text=self.artist_input.text())
            audio["TALB"] = TALB(encoding=3, text=self.album_input.text())

            if self.cover_data:
                audio["APIC"] = APIC(
                    encoding=3,
                    mime='image/jpeg',
                    type=3,  # Cover (front)
                    desc='Cover',
                    data=self.cover_data
                )

            audio.save(self.file_path)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not save metadata:\n{e}")