# views/match_review_dialog.py

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFrame
)
from PyQt6.QtCore import Qt
import os

class MatchReviewDialog(QDialog):
    """Walk the uncertain matches one at a time. Each decision is emitted in
    `results` as (row, track_id, accepted) so the caller can persist it."""

    def __init__(self, uncertain, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Review Matches")
        self.setMinimumSize(720, 460)
        self.uncertain = uncertain
        self.index = 0
        self.results = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        self.progress = QLabel()
        self.progress.setStyleSheet("color: #b3b3b3; font-size: 12px;")
        root.addWidget(self.progress)

        self.csv_label = QLabel()
        self.csv_label.setWordWrap(True)
        self.csv_label.setStyleSheet(
            "color: #ffffff; font-size: 17px; font-weight: 700;"
        )
        root.addWidget(self.csv_label)

        hint = QLabel("Pick the right file, or skip if it isn't in your library.")
        hint.setStyleSheet("color: #b3b3b3; font-size: 12px;")
        root.addWidget(hint)

        self.candidates = QListWidget()
        self.candidates.setObjectName("playlistWidget")
        self.candidates.itemDoubleClicked.connect(lambda _: self._accept())
        root.addWidget(self.candidates, stretch=1)

        buttons = QHBoxLayout()
        self.skip_btn = QPushButton("Not in library")
        self.skip_btn.setObjectName("headerButton")
        self.skip_btn.clicked.connect(self._skip)

        self.accept_btn = QPushButton("Use selected")
        self.accept_btn.setObjectName("accentButton")
        self.accept_btn.clicked.connect(self._accept)
        self.candidates.itemSelectionChanged.connect(
            lambda: self.accept_btn.setEnabled(
                self.candidates.currentItem() is not None
            )
        )


        buttons.addWidget(self.skip_btn)
        buttons.addWidget(self.accept_btn)
        buttons.addStretch()
        root.addLayout(buttons)

        self._show_current()

    def _show_current(self):
        if self.index >= len(self.uncertain):
            self.accept()
            return

        row, cands = self.uncertain[self.index]
        self.progress.setText(f"{self.index + 1} of {len(self.uncertain)}")
        self.csv_label.setText(row["label"])

        self.candidates.clear()
        for cand, score in cands:
            fname = os.path.basename(cand["path"])
            dur = ""
            if cand.get("ms"):
                secs = cand["ms"] // 1000
                dur = f"  [{secs // 60}:{secs % 60:02d}]"
            title = cand["title"] or fname
            artist = cand["artist"] or "Unknown Artist"
            item = QListWidgetItem(f"{fname}    ({score:.2f})")
            item.setToolTip(f"{title} — {artist}{dur}\n{cand['path']}")
            item.setData(Qt.ItemDataRole.UserRole, cand["id"])
            self.candidates.addItem(item)

        self.candidates.setCurrentRow(-1)
        self.accept_btn.setEnabled(False)


    def _accept(self):
        row, _ = self.uncertain[self.index]
        item = self.candidates.currentItem()
        if item is None:
            return
        self.results.append(
            (row, item.data(Qt.ItemDataRole.UserRole), True)
        )
        self.index += 1
        self._show_current()

    def _skip(self):
        row, _ = self.uncertain[self.index]
        self.results.append((row, None, False))
        self.index += 1
        self._show_current()
