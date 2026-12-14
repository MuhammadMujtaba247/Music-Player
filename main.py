# main.py

import sys
import os
import random
import csv
import re
import unicodedata
from difflib import SequenceMatcher

# --- VLC DLL Fix ---
if sys.platform == "win32":
    vlc_path_64 = r"C:\Program Files\VideoLAN\VLC"
    vlc_path_32 = r"C:\Program Files (x86)\VideoLAN\VLC"
    if os.path.exists(vlc_path_64):
        vlc_path = vlc_path_64
    elif os.path.exists(vlc_path_32):
        vlc_path = vlc_path_32
    else:
        print("❌ VLC not found! Please install VLC from https://www.videolan.org/vlc/")
        vlc_path = None
    if vlc_path:
        os.add_dll_directory(vlc_path)
        os.environ["PYTHON_VLC_LIB_PATH"] = os.path.join(vlc_path, "libvlc.dll")

import vlc
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QStackedWidget, QMenu, QFileDialog,
    QMessageBox, QDialog, QSlider, QPushButton, QListWidgetItem, QInputDialog, QLabel, QListWidget
)
from PyQt6.QtCore import Qt, QTimer, QPoint, QSettings, QByteArray, QSize
from PyQt6.QtGui import QPixmap, QIcon
import mutagen
from mutagen.id3 import ID3
import mutagen.flac
from mutagen import File as MutagenFile

# Module Imports
from library import Library
from theme_manager import ThemeManager
from settings_dialog import SettingsDialog
from metadata_dialog import EditMetadataDialog
from views.full_view import create_full_page
from views.mini_top_view import create_mini_top_page
from views.mini_bottom_view import create_mini_bottom_page
from views.match_review_dialog import MatchReviewDialog


_NOISE_RE = re.compile(
    r"[\(\[]\s*(official\s*(music\s*)?(video|audio)|lyrics?|audio|video|mv|hd|hq|4k|"
    r"explicit|clean|remaster(ed)?|radio edit|with lyrics|\d{3,4}\s*kbps)\s*[\)\]]",
    re.IGNORECASE,
)
_BRACKET_RE = re.compile(r"[\(\[\{]([^\)\]\}]*)[\)\]\}]")
_FEAT_RE = re.compile(r"\b(feat\.?|ft\.?|featuring|prod\.?)\b.*$", re.IGNORECASE)
DURATION_TOLERANCE_MS = 3000       # within 3s: near-proof
DURATION_HARD_FAIL_MS = 15000      # more than 15s off: almost certainly wrong
AUTO_ACCEPT = 0.90
REVIEW_FLOOR = 0.10
STRICT_PASS = 0.85

def read_tags(file_path):
    """Read title/artist/album/duration/cover from any format mutagen supports.
    Missing tags come back as None so callers can decide the fallback."""
    info = {"title": None, "artist": None, "album": None,
            "duration_ms": None, "cover": None}
    try:
        audio = mutagen.File(file_path, easy=True)
        if audio is None:
            return info
        if audio.tags:
            def first(key):
                val = audio.tags.get(key)
                if isinstance(val, list):
                    return str(val[0]) if val else None
                return str(val) if val else None
            info["title"] = first("title")
            info["artist"] = first("artist")
            info["album"] = first("album")
        if audio.info is not None and getattr(audio.info, "length", None):
            info["duration_ms"] = int(audio.info.length * 1000)
    except Exception:
        pass

    # Cover art needs the non-easy handle; formats differ, so try both paths.
    try:
        raw = mutagen.File(file_path)
        if raw is None:
            return info
        if isinstance(raw.tags, mutagen.id3.ID3) and raw.tags.getall("APIC"):
            info["cover"] = raw.tags.getall("APIC")[0].data
        elif hasattr(raw, "pictures") and raw.pictures:
            info["cover"] = raw.pictures[0].data
        elif isinstance(raw.tags, mutagen.flac.FLAC) and raw.tags.pictures:
            info["cover"] = raw.tags.pictures[0].data
    except Exception:
        pass
    return info

def _clean(text):
    if not text:
        return ""
    # NFKD then drop combining marks: "Motörhead" -> "motorhead", not "mot orhead"
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    text = _NOISE_RE.sub(" ", text)

    # Drop a bracket only when it looks like noise; keep real title parts.
    def _drop_if_noise(m):
        inner = m.group(1).strip().lower()
        if not inner:
            return " "
        if re.search(r"\b(feat|ft|prod|remix|version|live|edit|mix|remaster)\b", inner):
            return " "
        if inner in ("official video", "official audio", "lyrics", "audio",
                     "video", "mv", "hd", "hq", "4k", "explicit", "clean"):
            return " "
        return " " + inner + " "

    text = _BRACKET_RE.sub(_drop_if_noise, text)
    text = _FEAT_RE.sub(" ", text)
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())

def _split_filename(stem):
    """'Title Artist1;Artist2' -> (title, artist). Falls back to (stem, '')."""
    # your files are "Title Artist1;Artist2" — artist list starts at the first ';'
    if ";" in stem:
        head, tail = stem.split(";", 1)
        # the artist block starts at the last space-separated word before the ';'
        parts = head.rsplit(" ", 1)
        if len(parts) == 2:
            return parts[0].strip(), (parts[1] + ";" + tail).strip()
        return head.strip(), tail.strip()
    # "Artist - Title" style files
    for sep in (" - ", " – ", " — "):
        if sep in stem:
            left, right = stem.split(sep, 1)
            return right.strip(), left.strip()
    return stem.strip(), ""

def _duration_ms(path):
    try:
        f = MutagenFile(path)
        if f is not None and getattr(f, "info", None) and getattr(f.info, "length", None):
            return int(f.info.length * 1000)
    except Exception:
        pass
    return None

def _ratio(a, b):
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0

    r = SequenceMatcher(None, a, b).ratio()
    r2 = SequenceMatcher(None, a.replace(" ", ""), b.replace(" ", "")).ratio()

    ta, tb = a.split(), b.split()
    sa, sb = set(ta), set(tb)
    if sa and sb:
        shared = sa & sb
        # coverage of the shorter side, damped by coverage of the longer side
        short_cov = len(shared) / min(len(sa), len(sb))
        long_cov = len(shared) / max(len(sa), len(sb))
        token = short_cov * (0.5 + 0.5 * long_cov)
        # one shared word out of several on both sides is weak evidence
        if len(shared) == 1 and len(sa) > 1 and len(sb) > 1:
            token *= 0.5
    else:
        token = 0.0

    return max(r, r2, token)

def _duration_score(want_ms, have_ms):
    """1.0 for a near-exact duration, falling off, hard 0 past the tolerance."""
    if not want_ms or not have_ms:
        return None                    # unknown on either side: no opinion
    diff = abs(want_ms - have_ms)
    if diff <= DURATION_TOLERANCE_MS:
        return 1.0
    if diff >= DURATION_HARD_FAIL_MS:
        return 0.0
    span = DURATION_HARD_FAIL_MS - DURATION_TOLERANCE_MS
    return 1.0 - (diff - DURATION_TOLERANCE_MS) / span

def _base_score(want_title, want_artist, have_title, have_artist,
                want_ms=None, have_ms=None):
    """Title + artist + duration, 0..1."""
    t = _ratio(want_title, have_title)
    a = _ratio(want_artist, have_artist)

    # Word-boundary containment only: "one" should not match inside "someone"
    def _contains(needle, hay):
        if not needle or not hay:
            return False
        return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", hay) is not None

    if _contains(want_title, have_title) or _contains(have_title, want_title):
        t = max(t, 0.92)
    if _contains(want_artist, have_artist) or _contains(have_artist, want_artist):
        a = max(a, 0.90)

    # short titles carry less signal, so lean on the artist more
    title_words = len(want_title.split()) if want_title else 0
    w_t = 0.75 if title_words >= 2 else 0.60
    text_score = w_t * t + (1.0 - w_t) * a

    d = _duration_score(want_ms, have_ms)
    if d is None:
        return text_score
    if d == 0.0:
        return 0.0
    return 0.85 * text_score + 0.15 * d

def _score(want_title, want_artist, have_title, have_artist,
           want_ms=None, have_ms=None, feedback=None, track_id=None):
    """Full score, including any past decision about this exact pair."""
    if feedback and track_id in feedback:
        return 1.0 if feedback[track_id] else 0.0
    return _base_score(want_title, want_artist, have_title, have_artist,
                       want_ms, have_ms)

def _artist_ok(want_artist, have_artist):
    if not want_artist or not have_artist:
        return True
    ta = set(want_artist.split())
    tb = set(have_artist.split())
    if ta & tb:
        return True
    return SequenceMatcher(None, want_artist, have_artist).ratio() >= 0.75


class MusicPlayerWidget(QWidget):
    MODES = ["sequential", "repeat_all", "repeat_one", "shuffle"]

    # --- SVG Templates with {color} placeholders ---
    SVG_ICONS = {
        "play": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M320-200v-560l440 280-440 280Zm80-280Zm0 134 210-134-210-134v268Z"/></svg>',
        "pause": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M520-200v-560h240v560H520Zm-320 0v-560h240v560H200Zm400-80h80v-400h-80v400Zm-320 0h80v-400h-80v400Zm0-400v400-400Zm320 0v400-400Z"/></svg>',
        "next": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M100-240v-480l360 240-360 240Zm400 0v-480l360 240-360 240ZM180-480Zm400 0Zm-400 90 136-90-136-90v180Zm400 0 136-90-136-90v180Z"/></svg>',
        "prev": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M860-240 500-480l360-240v480Zm-400 0L100-480l360-240v480Zm-80-240Zm400 0Zm-400 90v-180l-136 90 136 90Zm400 0v-180l-136 90 136 90Z"/></svg>',
        "sequential": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="m670-140 160-100-160-100v200ZM240-600h480v-80H240v80ZM720-40q-83 0-141.5-58.5T520-240q0-83 58.5-141.5T720-440q83 0 141.5 58.5T920-240q0 83-58.5 141.5T720-40ZM120-80v-680q0-33 23.5-56.5T200-840h560q33 0 56.5 23.5T840-760v267q-19-9-39-15t-41-9v-243H200v562h243q5 31 15.5 59T486-86l-6 6-60-60-60 60-60-60-60 60-60-60-60 60Zm120-200h203q3-21 9-41t15-39H240v80Zm0-160h284q38-37 88.5-58.5T720-520H240v80Zm-40 242v-562 562Z"/></svg>',
        "shuffle": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M560-160v-80h104L537-367l57-57 126 126v-102h80v240H560Zm-344 0-56-56 504-504H560v-80h240v240h-80v-104L216-160Zm151-377L160-744l56-56 207 207-56 56Z"/></svg>',
        "repeat_all": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M280-80 120-240l160-160 56 58-62 62h406v-160h80v240H274l62 62-56 58Zm-80-440v-240h486l-62-62 56-58 160 160-160 160-56-58 62-62H280v160h-80Z"/></svg>',
        "repeat_one": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M460-360v-180h-60v-60h120v240h-60ZM280-80 120-240l160-160 56 58-62 62h406v-160h80v240H274l62 62-56 58Zm-80-440v-240h486l-62-62 56-58 160 160-160 160-56-58 62-62H280v160h-80Z"/></svg>',
        "volume": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M560-131v-82q90-26 145-100t55-168q0-94-55-168T560-749v-82q124 28 202 125.5T840-481q0 127-78 224.5T560-131ZM120-360v-240h160l200-200v640L280-360H120Zm440 40v-322q47 22 73.5 66t26.5 96q0 51-26.5 94.5T560-320ZM400-606l-86 86H200v80h114l86 86v-252ZM300-480Z"/></svg>',
        "folder": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="M160-160q-33 0-56.5-23.5T80-240v-480q0-33 23.5-56.5T160-800h240l80 80h360q33 0 56.5 23.5T880-640H440l-80-80H160v480l96-320h652l-96 320q-11 36-41 58t-69 22H160Z"/></svg>',
        "edit": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="#e3e3e3"><path d="M200-200h57l391-391-57-57-391 391v57Zm-80 80v-170l528-527q12-11 26.5-17t30.5-6q16 0 31 6t26 18l55 56q12 11 17.5 26t5.5 30q0 16-5.5 30.5T817-647L290-120H120Zm640-584-56-56 56 56Zm-141 85-28-29 57 57-29-28Z"/></svg>',
        "settings": '<svg xmlns="http://www.w3.org/2000/svg" height="24px" viewBox="0 -960 960 960" width="24px" fill="{color}"><path d="m370-80-16-128q-13-5-24.5-12T307-235l-119 50L78-396l103-75q-1-7-1-13.5v-27q0-6.5 1-13.5L78-564l110-189 119 50q11-8 23-15t24.5-12l16-128h220l16 128q13 5 24.5 12t22.5 15l119-50 110 189-103 75q1 7 1 13.5v27q0 6.5-2 13.5l103 75-110 189-119-50q-11 8-23 15t-24.5 12L590-80H370Zm70-80h79l14-106q31-8 57.5-23.5T639-327l99 41 39-68-86-65q5-14 7-29.5t2-31.5q0-16-2-31.5t-7-29.5l86-65-39-68-99 42q-23-23-49.5-38.5T533-774l-14-106h-79l-14 106q-31 8-57.5 23.5T321-633l-99-41-39 68 86 64q-5 15-7 30t-2 32q0 16 2 31.5t7 30.5l-86 65 39 68 99-42q23 23 49.5 38.5T427-266l14 106Zm40-180q58 0 99-41t41-99q0-58-41-99t-99-41q-58 0-99 41t-41 99q0 58 41 99t99 41Zm0-140Z"/></svg>'
    }

    def __init__(self):
        super().__init__()
        self.playlist = []          # list of track IDs, not paths
        self.current_index = -1
        self.current_playlist_id = None
        self.is_slider_pressed = False
        self.play_mode_index = 0

        self.library = Library()
        self.theme_manager = ThemeManager()
        self.settings = QSettings("MyMusicPlayer", "Settings")

        self.instance = vlc.Instance()
        self.player = self.instance.media_player_new()

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.init_ui()

        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.update_ui)
        self.timer.start()

        self.drag_position = QPoint()
        self.auto_load_last_state()
        self.refresh_sidebar_playlists()

    def get_svg_icon(self, icon_name, color):
        """Generates a QIcon by injecting the color into the raw SVG string."""
        svg_str = self.SVG_ICONS[icon_name].format(color=color)
        pixmap = QPixmap()
        pixmap.loadFromData(QByteArray(svg_str.encode('utf-8')), "SVG")
        return QIcon(pixmap)

    def get_current_palette(self):
        """Helper to directly grab the active color palette dictionary from ThemeManager."""
        try:
            return ThemeManager.THEMES[self.theme_manager.theme_name][self.theme_manager.mode]
        except Exception:
            return ThemeManager.THEMES["iOS / Default"]["dark"]

    def init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)

        self.container = QWidget()
        self.container.setObjectName("mainContainer")
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(10, 10, 10, 10)

        self.view_menu = QMenu(self)
        self.view_menu.addAction("Full Player", lambda: self.switch_view("full"))
        self.view_menu.addAction("Mini Card View", lambda: self.switch_view("mini_top"))
        self.view_menu.addAction("Compact Bar View", lambda: self.switch_view("mini_bottom"))
        self.view_menu.addSeparator()
        self.view_menu.addAction("Settings...", self.open_settings)

        self.stack = QStackedWidget()
        self.full_page = create_full_page(self)
        self.mini_top_page = create_mini_top_page(self)
        self.mini_bottom_page = create_mini_bottom_page(self)

        self.stack.addWidget(self.full_page)
        self.stack.addWidget(self.mini_top_page)
        self.stack.addWidget(self.mini_bottom_page)

        self.container_layout.addWidget(self.stack)
        self.main_layout.addWidget(self.container)

        self.apply_theme()
        self.switch_view("full")

    def update_icons(self):
        palette = self.get_current_palette()
        text_color = palette['text']

        prev_icon = self.get_svg_icon("prev", text_color)
        next_icon = self.get_svg_icon("next", text_color)

        self.full_prev_btn.setIcon(prev_icon)
        self.full_next_btn.setIcon(next_icon)
        self.mini_top_prev_btn.setIcon(prev_icon)
        self.mini_top_next_btn.setIcon(next_icon)
        self.mini_bottom_prev_btn.setIcon(prev_icon)
        self.mini_bottom_next_btn.setIcon(next_icon)

        vol_icon = self.get_svg_icon("volume", text_color)
        self.full_vol_btn.setIcon(vol_icon)
        self.mini_top_vol_btn.setIcon(vol_icon)
        self.mini_bottom_vol_btn.setIcon(vol_icon)

        folder_icon = self.get_svg_icon("folder", text_color)
        settings_icon = self.get_svg_icon("settings", text_color)
        edit_icon = self.get_svg_icon("edit", text_color)

        self.full_load_btn.setIcon(folder_icon)
        self.full_edit_btn.setIcon(edit_icon)

        for btn in [self.full_opt_btn, self.mini_top_opt_btn, self.mini_bottom_opt_btn]:
            btn.setIcon(settings_icon)

        self.set_play_button_state(self.player.is_playing())
        self.update_mode_icons()

    def apply_theme(self):
        self.setStyleSheet(self.theme_manager.get_stylesheet())
        self.update_icons()

    def open_settings(self):
        dialog = SettingsDialog(self.theme_manager, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.apply_theme()

    # ------------------ View Switcher ------------------
    def switch_view(self, mode):
        if mode in ("mini_top", "mini_bottom"):
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        if mode == "full":
            self.stack.setCurrentWidget(self.full_page)
            self.setGeometry(self.screen().availableGeometry())
        elif mode == "mini_top":
            self.stack.setCurrentWidget(self.mini_top_page)
            self.setFixedSize(280, 150)
        elif mode == "mini_bottom":
            self.stack.setCurrentWidget(self.mini_bottom_page)
            self.setFixedSize(650, 60)

        self.show()

    # ------------------ Playback Mode Cycling ------------------
    def cycle_play_mode(self):
        self.play_mode_index = (self.play_mode_index + 1) % len(self.MODES)
        self.update_mode_icons()
        self.save_current_state()

    def update_mode_icons(self):
        palette = self.get_current_palette()
        mode_name = self.MODES[self.play_mode_index]
        icon = self.get_svg_icon(mode_name, palette['text'])

        for btn in [self.full_mode_btn, self.mini_top_mode_btn, self.mini_bottom_mode_btn]:
            btn.setIcon(icon)
            btn.setText("")

    # ------------------ Volume Popup ------------------
    def toggle_volume_popup(self):
        if hasattr(self, "vol_popup") and self.vol_popup.isVisible():
            self.vol_popup.close()
            return

        self.vol_popup = QDialog(self, Qt.WindowType.Popup)
        self.vol_popup.setObjectName("volPopup")
        self.vol_popup.setFixedSize(36, 110)

        layout = QVBoxLayout(self.vol_popup)
        layout.setContentsMargins(6, 8, 6, 8)

        vol_slider = QSlider(Qt.Orientation.Vertical)
        vol_slider.setRange(0, 100)
        vol_slider.setValue(self.player.audio_get_volume())
        vol_slider.valueChanged.connect(lambda v: self.player.audio_set_volume(v))

        layout.addWidget(vol_slider, alignment=Qt.AlignmentFlag.AlignCenter)

        sender_btn = self.sender()
        if sender_btn:
            btn_pos = sender_btn.mapToGlobal(QPoint(0, 0))
            self.vol_popup.move(btn_pos.x() - 2, btn_pos.y() - 115)
        self.vol_popup.show()

    # ------------------ Library & Folder Import ------------------
    def auto_load_last_state(self):
        saved_mode_idx = int(self.settings.value("play_mode_index", 0))
        if 0 <= saved_mode_idx < len(self.MODES):
            self.play_mode_index = saved_mode_idx
        self.update_mode_icons()

        # --- Restore the working list: saved playlist first, folder as fallback ---
        saved_pl = self.settings.value("current_playlist_id", None)
        restored = False

        if saved_pl is not None:
            try:
                playlist_id = int(saved_pl)
            except (TypeError, ValueError):
                playlist_id = None

            if playlist_id is not None:
                # Playlist may have been deleted since last run
                if any(p["id"] == playlist_id for p in self.library.list_playlists()):
                    self.current_playlist_id = playlist_id
                    self.playlist = [
                        t["id"] for t in self.library.get_playlist_tracks(playlist_id)
                    ]
                    self.refresh_playlist_ui()
                    restored = True
                else:
                    self.settings.remove("current_playlist_id")

        if not restored:
            last_folder = self.settings.value("last_folder", "")
            if last_folder and os.path.exists(last_folder):
                self.import_and_load_folder(last_folder, autoplay=False)
                restored = self.full_playlist.count() > 0

        if not restored:
            self.current_index = -1
            return

        # --- Restore last selected track (works for either branch) ---
        saved_track_id = self.settings.value("last_track_id", None)
        saved_time_ms = int(self.settings.value("last_time_ms", 0))

        if saved_track_id is not None:
            try:
                saved_track_id = int(saved_track_id)
            except (TypeError, ValueError):
                saved_track_id = None

        if saved_track_id is not None and saved_track_id in self.playlist:
            index = self.playlist.index(saved_track_id)
            self.full_playlist.setCurrentRow(index)
            self.current_index = index
            self.load_track_paused(index)
        elif self.playlist:
            # Saved track isn't here any more: fall back to the first row
            self.full_playlist.setCurrentRow(0)
            self.current_index = 0
            self.load_track_paused(0)
        else:
            self.current_index = -1

    def restore_playback_position(self, target_ms):
        self.player.set_time(target_ms)
        self.player.pause()
        self.set_play_button_state(False)

    def save_current_state(self):
        self.settings.setValue("play_mode_index", self.play_mode_index)
        if self.current_playlist_id is not None:
            self.settings.setValue("current_playlist_id", self.current_playlist_id)
        else:
            self.settings.remove("current_playlist_id")
        if 0 <= self.current_index < len(self.playlist):
            self.settings.setValue("last_track_id", self.playlist[self.current_index])
        if self.player.get_length() > 0:
            self.settings.setValue("last_time_ms", self.player.get_time())

    def load_folder(self):
        """Open Folder now imports into the library and loads the result as the
        working playlist. Re-opening the same folder refreshes metadata without
        creating duplicates."""
        last_folder = self.settings.value("last_folder", "")
        folder = QFileDialog.getExistingDirectory(
            self, "Add Music Folder to Library", last_folder if os.path.exists(last_folder) else ""
        )
        if not folder:
            return

        self.settings.setValue("last_folder", folder)
        self.import_and_load_folder(folder, autoplay=True)

    def import_and_load_folder(self, folder_path, autoplay=False):
        supported = (".mp3", ".flac", ".m4a", ".ogg", ".wav")
        try:
            names = sorted(
                f for f in os.listdir(folder_path) if f.lower().endswith(supported)
            )
        except OSError as e:
            QMessageBox.warning(self, "Cannot Read Folder", f"Could not open folder:\n{e}")
            return

        if not names:
            if autoplay:
                QMessageBox.information(self, "No Tracks Found", "No supported audio files found in this folder.")
            return

        # Only detach from the saved playlist once we know the import will work.
        self.current_playlist_id = None
        self.settings.remove("current_playlist_id")

        track_ids = []
        for name in names:
            full = os.path.join(folder_path, name)
            tags = read_tags(full)
            track_id = self.library.add_track(
                full,
                title=tags["title"] or os.path.splitext(name)[0],
                artist=tags["artist"] or "Unknown Artist",
                album=tags["album"],
                duration_ms=tags["duration_ms"],
            )
            track_ids.append(track_id)

        self.playlist = track_ids
        self.current_index = -1
        self.refresh_playlist_ui()
        self.refresh_sidebar_playlists()

        if autoplay:
            self.play_track_at_index(0)

    def refresh_playlist_widget(self):
        """Rebuild the list widget from self.playlist (ids) using DB metadata."""
        self.full_playlist.clear()
        for track_id in self.playlist:
            track = self.library.get_track(track_id)
            if not track:
                continue
            label = self.display_name(track)
            self.full_playlist.addItem(label)
            item = self.full_playlist.item(self.full_playlist.count() - 1)
            item.setData(Qt.ItemDataRole.UserRole, track_id)

    def _persist_add(self, track_id, position=None):
        if self.current_playlist_id is not None:
            self.library.add_to_playlist(self.current_playlist_id, track_id, position)

    def _persist_remove(self, track_id):
        if self.current_playlist_id is not None:
            self.library.remove_from_playlist(self.current_playlist_id, track_id)

    def _persist_move(self, track_id, new_position):
        if self.current_playlist_id is not None:
            self.library.move_in_playlist(self.current_playlist_id, track_id, new_position)

    @staticmethod
    def display_name(track):
        title = track.get("title") or os.path.basename(track["path"])
        artist = track.get("artist")
        if artist and artist != "Unknown Artist":
            return f"{artist} — {title}"
        return title

    # ------------------ Core Playback Control ------------------
    def load_track_into_player(self, track, autoplay=True):
        """Given a track row from the DB, point VLC at it and refresh the UI."""
        path = track["path"]
        if not os.path.exists(path):
            QMessageBox.warning(
                self, "File Missing",
                f"This file has moved or been deleted:\n{path}\n\n"
                "It will stay in the library but cannot be played."
            )
            return False

        media = self.instance.media_new(path)
        self.player.set_media(media)
        if autoplay:
            self.player.play()
            self.set_play_button_state(True)
        self.update_track_metadata(track)
        self.save_current_state()
        return True

    def load_track_paused(self, index):
        """Load a track into VLC without starting playback, then seek to the
        saved position so the UI shows where the user left off."""
        if not (0 <= index < len(self.playlist)):
            return
        track_id = self.playlist[index]
        track = self.library.get_track(track_id)
        if not track:
            return
        self.current_index = index
        if self.load_track_into_player(track, autoplay=False):
            self.refresh_playlist_ui()
            saved_time_ms = int(self.settings.value("last_time_ms", 0))
            if saved_time_ms > 0:
                self.restore_playback_position(saved_time_ms)

    def play_track_at_index(self, index):
        if 0 <= index < len(self.playlist):
            track_id = self.playlist[index]
            track = self.library.get_track(track_id)
            if not track:
                return
            self.current_index = index
            if self.load_track_into_player(track, autoplay=True):
                self.refresh_playlist_ui()

    def play_selected_item(self, item):
        track_id = item.data(Qt.ItemDataRole.UserRole)
        if track_id in self.playlist:
            self.play_track_at_index(self.playlist.index(track_id))

    def toggle_playback(self):
        if not self.playlist:
            return
        if self.player.get_state() in (vlc.State.NothingSpecial, vlc.State.Stopped):
            self.play_track_at_index(self.current_index if self.current_index >= 0 else 0)
            return

        if self.player.is_playing():
            self.player.pause()
            self.set_play_button_state(False)
            self.save_current_state()
        else:
            self.player.play()
            self.set_play_button_state(True)

    def play_previous(self):
        if not self.playlist:
            return
        mode = self.MODES[self.play_mode_index]
        if mode == "shuffle":
            idx = random.randint(0, len(self.playlist) - 1)
        else:
            idx = (self.current_index - 1) % len(self.playlist)
        self.play_track_at_index(idx)

    def play_next(self):
        if not self.playlist:
            return
        mode = self.MODES[self.play_mode_index]

        if mode == "repeat_one":
            self.play_track_at_index(self.current_index)
        elif mode == "shuffle":
            idx = random.randint(0, len(self.playlist) - 1)
            self.play_track_at_index(idx)
        elif mode == "repeat_all":
            idx = (self.current_index + 1) % len(self.playlist)
            self.play_track_at_index(idx)
        else:  # sequential
            if self.current_index < len(self.playlist) - 1:
                self.play_track_at_index(self.current_index + 1)

    def set_play_button_state(self, is_playing):
        palette = self.get_current_palette()
        color = palette['accent_text']

        icon_name = "pause" if is_playing else "play"
        icon = self.get_svg_icon(icon_name, color)

        for btn in [self.full_play, self.mini_top_play, self.mini_bottom_play]:
            btn.setIcon(icon)
            btn.setText("")

    def update_track_metadata(self, track):
        """`track` is a DB row dict, so this no longer touches the filesystem
        for tags. Cover art is still read from the file, since we don't store
        image blobs in the DB."""
        title = track.get("title") or os.path.basename(track["path"])
        artist = track.get("artist") or "Unknown Artist"

        self.full_title.setText(title)
        self.full_artist.setText(artist)

        if hasattr(self, "set_mini_top_title_elided"):
            self.set_mini_top_title_elided(title)
        elif hasattr(self, "mini_top_title"):
            self.mini_top_title.setText(title)
        self.mini_top_artist.setText(artist)

        if hasattr(self, "set_mini_bottom_title_elided"):
            self.set_mini_bottom_title_elided(title)
        elif hasattr(self, "mini_bottom_title"):
            self.mini_bottom_title.setText(title)

        cover_pixmap = None
        if os.path.exists(track["path"]):
            cover_data = read_tags(track["path"])["cover"]
            if cover_data:
                pixmap = QPixmap()
                if pixmap.loadFromData(cover_data):
                    cover_pixmap = pixmap

        if cover_pixmap and not cover_pixmap.isNull():
            self.full_cover.setPixmap(cover_pixmap.scaled(
                220, 220,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation))
        else:
            self.full_cover.setText("No Cover")

        if cover_pixmap and not cover_pixmap.isNull() and hasattr(self, "side_cover"):
            self.side_cover.setPixmap(cover_pixmap.scaled(
                220, 220,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation))
            self.side_title.setText(title)
            self.side_artist.setText(artist)

    def on_slider_pressed(self):
        self.is_slider_pressed = True

    def on_slider_released(self):
        slider = self.sender()
        if slider and self.player.get_length() > 0:
            val = slider.value()
            target_ms = int((val / 1000.0) * self.player.get_length())
            self.player.set_time(target_ms)
            self.save_current_state()
        self.is_slider_pressed = False

    def on_slider_moved(self, position):
        length = self.player.get_length()
        if length > 0:
            current_ms = int((position / 1000.0) * length)
            current_str = self.format_time(current_ms)
            self.full_time_current.setText(current_str)
            self.mini_top_time_current.setText(current_str)
            self.mini_bottom_time_current.setText(current_str)

    def update_ui(self):
        if not self.player.is_playing() and not self.is_slider_pressed:
            if self.player.get_state() == vlc.State.Ended:
                self.play_next()
            return

        length = self.player.get_length()
        time_ms = self.player.get_time()

        if length > 0 and not self.is_slider_pressed:
            slider_val = int((time_ms / length) * 1000)
            self.full_slider.setValue(slider_val)
            self.mini_top_slider.setValue(slider_val)
            self.mini_bottom_slider.setValue(slider_val)

            current_str = self.format_time(time_ms)
            remaining_ms = length - time_ms
            remaining_str = f"-{self.format_time(remaining_ms)}"
            total_str = self.format_time(length)

            self.full_time_current.setText(current_str)
            self.full_time_total.setText(total_str)

            self.mini_top_time_current.setText(current_str)
            self.mini_top_time_total.setText(remaining_str)

            self.mini_bottom_time_current.setText(current_str)
            self.mini_bottom_time_total.setText(total_str)

    def format_time(self, ms):
        seconds = int(ms / 1000)
        minutes = seconds // 60
        sec_rem = seconds % 60
        return f"{minutes}:{sec_rem:02d}"

    def open_metadata_editor(self):
        selected = self.full_playlist.currentRow()
        if selected < 0 or selected >= len(self.playlist):
            QMessageBox.warning(self, "No Selection", "Please select a song from the playlist first.")
            return
        track = self.library.get_track(self.playlist[selected])
        if not track:
            return
        editor = EditMetadataDialog(track["path"], self)
        if editor.exec() == QDialog.DialogCode.Accepted:
            # Re-read tags from disk and push them back into the DB row.
            tags = read_tags(track["path"])
            self.library.add_track(
                track["path"],
                title=tags["title"] or os.path.splitext(os.path.basename(track["path"]))[0],
                artist=tags["artist"] or "Unknown Artist",
                album=tags["album"],
                duration_ms=tags["duration_ms"],
            )
            self.refresh_playlist_widget()
            self.update_track_metadata(self.library.get_track(track["id"]))

    # ------------------ Window Dragging & Close Event ------------------
    def closeEvent(self, event):
        self.save_current_state()
        self.library.close()
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

        # ------------------ Playlist Management ------------------
    
    def refresh_playlist_ui(self):
        self.refresh_playlist_widget()
        n = len(self.playlist)
        self.full_playlist_count.setText(f"{n} track" if n == 1 else f"{n} tracks")

    def _track_label(self, track):
        return self.display_name(track)

    def add_files_to_playlist(self):
        last_folder = self.settings.value("last_folder", "")
        files, _ = QFileDialog.getOpenFileNames(
            self, "Add Tracks",
            last_folder if os.path.exists(last_folder) else "",
            "Audio Files (*.mp3 *.flac *.m4a *.ogg *.wav)"
        )
        if not files:
            return
        for path in files:
            tags = read_tags(path)
            track_id = self.library.add_track(
                path,
                title=tags["title"] or os.path.splitext(os.path.basename(path))[0],
                artist=tags["artist"] or "Unknown Artist",
                album=tags["album"],
                duration_ms=tags["duration_ms"],
            )
            if track_id not in self.playlist:
                self.playlist.append(track_id)
                self._persist_add(track_id)
        self.refresh_playlist_ui()

    def remove_selected_from_playlist(self):
        row = self.full_playlist.currentRow()
        if not (0 <= row < len(self.playlist)):
            return
        removed_id = self.playlist[row]
        self._persist_remove(removed_id)
        self.playlist.pop(row)
        if row == self.current_index:
            self.player.stop()
            self.set_play_button_state(False)
            self.current_index = -1
        elif row < self.current_index:
            self.current_index -= 1
        self.refresh_playlist_ui()

    def on_playlist_reordered(self, *args):
        new_order = [
            self.full_playlist.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.full_playlist.count())
        ]
        current_id = (
            self.playlist[self.current_index]
            if 0 <= self.current_index < len(self.playlist) else None
        )
        self.playlist = new_order
        for pos, tid in enumerate(self.playlist):
            self._persist_move(tid, pos)

        if current_id in self.playlist:
            self.current_index = self.playlist.index(current_id)
        self.save_current_state()

    def clear_playlist(self):
        self.player.stop()
        self.set_play_button_state(False)
        self.playlist.clear()
        self.current_index = -1
        self.refresh_playlist_ui()
        self.refresh_sidebar_playlists()

    def show_playlist_menu(self, pos):
        item = self.full_playlist.itemAt(pos)
        if not item:
            return
        self.full_playlist.setCurrentItem(item)
        menu = QMenu(self)
        menu.addAction("Play", lambda: self.play_track_at_index(self.full_playlist.row(item)))
        menu.addAction("Edit Metadata", self.open_metadata_editor)
        menu.addSeparator()
        menu.addAction("Remove from Playlist", self.remove_selected_from_playlist)
        menu.exec(self.full_playlist.mapToGlobal(pos))

    def load_playlist(self, playlist_id):
        """Switch the working list to a saved playlist, keeping the current
        track and position if that track is in the new playlist."""
        current_track_id = (
            self.playlist[self.current_index]
            if 0 <= self.current_index < len(self.playlist) else None
        )
        current_time_ms = self.player.get_time() if self.player.get_length() > 0 else 0

        self.player.stop()
        self.set_play_button_state(False)

        self.current_playlist_id = playlist_id
        self.playlist = [t["id"] for t in self.library.get_playlist_tracks(playlist_id)]
        self.settings.setValue("current_playlist_id", playlist_id)

        # --- header label follows the selected playlist ---
        name = next(
            (p["name"] for p in self.library.list_playlists() if p["id"] == playlist_id),
            "Playlist",
        )
        self.full_playlist_label.setText(name)

        if current_track_id is not None and current_track_id in self.playlist:
            index = self.playlist.index(current_track_id)
            self.current_index = index
            self.refresh_playlist_ui()
            self.full_playlist.setCurrentRow(index)
            if self.load_track_into_player(self.library.get_track(current_track_id), autoplay=False):
                if current_time_ms > 0:
                    self.player.set_time(current_time_ms)
                self.set_play_button_state(False)
        else:
            self.current_index = -1
            self.refresh_playlist_ui()

        self.refresh_sidebar_playlists()

    def create_new_playlist(self, name):
        playlist_id = self.library.create_playlist(name)
        self.load_playlist(playlist_id)
        return playlist_id

    def prompt_new_playlist(self):
        name, ok = QInputDialog.getText(self, "New Playlist", "Playlist name:")
        if not ok or not name.strip():
            return
        playlist_id = self.library.create_playlist(name.strip())
        # Save whatever is currently in the working list into the new playlist.
        for pos, track_id in enumerate(self.playlist):
            self.library.add_to_playlist(playlist_id, track_id, pos)
        self.current_playlist_id = playlist_id
        self.settings.setValue("current_playlist_id", playlist_id)
        self.full_playlist_label.setText(name.strip())
        self.refresh_playlist_ui()
        self.refresh_sidebar_playlists()


        # ------------------ Sidebar Playlist List ------------------

    def refresh_sidebar_playlists(self):
        """Rebuild the left sidebar: one row per saved playlist."""
        if not hasattr(self, "full_playlist_list"):
            return
        self.full_playlist_list.blockSignals(True)
        self.full_playlist_list.clear()
        for pl in self.library.list_playlists():
            item = QListWidgetItem(f"{pl['name']}\n{pl['track_count']} tracks")
            item.setData(Qt.ItemDataRole.UserRole, pl["id"])
            self.full_playlist_list.addItem(item)
            if pl["id"] == self.current_playlist_id:
                self.full_playlist_list.setCurrentItem(item)
        self.full_playlist_list.blockSignals(False)

    def on_sidebar_playlist_clicked(self, item):
        playlist_id = item.data(Qt.ItemDataRole.UserRole)
        if playlist_id is None:
            return
        name = item.text().split("\n")[0]
        self.load_playlist(playlist_id)
        self.full_playlist_label.setText(name)

    def show_sidebar_menu(self, pos):
        item = self.full_playlist_list.itemAt(pos)
        if not item:
            return
        playlist_id = item.data(Qt.ItemDataRole.UserRole)
        name = item.text().split("\n")[0]

        menu = QMenu(self)
        menu.addAction("Play", lambda: self.on_sidebar_playlist_clicked(item))
        menu.addAction("Rename...", lambda: self.rename_playlist(playlist_id, name))
        menu.addSeparator()
        menu.addAction("Delete Playlist", lambda: self.delete_playlist(playlist_id))
        menu.exec(self.full_playlist_list.mapToGlobal(pos))

    def rename_playlist(self, playlist_id, current_name):
        name, ok = QInputDialog.getText(self, "Rename Playlist", "New name:", text=current_name)
        if not ok or not name.strip():
            return
        self.library.rename_playlist(playlist_id, name.strip())
        self.refresh_sidebar_playlists()
        if playlist_id == self.current_playlist_id:
            self.full_playlist_label.setText(name.strip())

    def delete_playlist(self, playlist_id):
        reply = QMessageBox.question(
            self, "Delete Playlist",
            "Delete this playlist? The songs stay in your library.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.library.delete_playlist(playlist_id)
        if playlist_id == self.current_playlist_id:
            self.player.stop()
            self.set_play_button_state(False)
            self.current_playlist_id = None
            self.playlist = []
            self.current_index = -1
            self.settings.remove("current_playlist_id")
            self.refresh_playlist_ui()
            self.full_playlist_label.setText("Unsaved list")
        self.refresh_sidebar_playlists()

    def show_queue_popup(self):
        """Small popup listing the next few tracks in the current list."""
        popup = QDialog(self, Qt.WindowType.Popup)
        popup.setObjectName("queuePopup")
        popup.setFixedSize(260, 220)
        layout = QVBoxLayout(popup)
        layout.setContentsMargins(10, 10, 10, 10)

        head = QLabel("Next up")
        head.setStyleSheet("font-weight: 700; font-size: 13px;")
        layout.addWidget(head)

        queue = QListWidget()
        queue.setObjectName("playlistWidget")
        if self.playlist:
            start = max(self.current_index + 1, 0)
            upcoming = self.playlist[start:] + self.playlist[:start]
            for track_id in upcoming[:30]:
                track = self.library.get_track(track_id)
                if track:
                    queue.addItem(self.display_name(track))
        else:
            queue.addItem("Nothing queued")
        layout.addWidget(queue)

        btn = self.queue_open_btn if hasattr(self, "queue_open_btn") else None
        if btn:
            pos = btn.mapToGlobal(QPoint(0, btn.height()))
            popup.move(pos.x() - 200, pos.y())
        popup.show()

    def import_playlist_from_csv(self):
        """Build a playlist from an Exportify CSV: strict pass, then loose pass,
        then a review dialog for the uncertain middle."""
        last_folder = self.settings.value("last_folder", "")
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Playlist CSV",
            last_folder if os.path.exists(last_folder) else "",
            "CSV Files (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, newline="", encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
        except OSError as e:
            QMessageBox.warning(self, "Cannot Read CSV", f"Could not open file:\n{e}")
            return

        if not rows:
            QMessageBox.information(self, "Empty CSV", "No rows found in that file.")
            return

        owned = []
        for track in self.library.list_all_tracks():
            stem = os.path.splitext(os.path.basename(track["path"]))[0]
            title = track.get("title") or ""
            artist = track.get("artist") or ""
            if not title or artist in ("", "Unknown Artist"):
                t, a = _split_filename(stem)
                title = title or t
                artist = a or artist
            ms = track.get("duration_ms") or _duration_ms(track["path"])
            owned.append({
                "id": track["id"],
                "path": track["path"],
                "title": _clean(title),
                "artist": _clean(artist),
                "ms": ms,
            })


        if not owned:
            QMessageBox.information(
                self, "Library Empty",
                "Add your music folder first so there's something to match against."
            )
            return

        default_name = os.path.splitext(os.path.basename(path))[0]
        name, ok = QInputDialog.getText(self, "Playlist Name", "Name:", text=default_name)
        if not ok or not name.strip():
            return

        # --- normalise the CSV rows once ---
        wanted = []
        for row in rows:
            title = (row.get("Track Name") or "").strip()
            raw_artists = (row.get("Artist Name(s)") or "").replace(";", ",").split(",")
            raw_artists = [a.strip() for a in raw_artists if a.strip()]
            artist = raw_artists[0] if raw_artists else ""

            if not title:
                continue
            raw_ms = (row.get("Duration (ms)") or "").strip()
            try:
                want_ms = int(raw_ms) if raw_ms else None
            except ValueError:
                want_ms = None
            wanted.append({
                "label": f"{artist} — {title}" if artist else title,
                "title": _clean(title),
                "artist": " ".join(_clean(a) for a in raw_artists),   # was a list
                "ms": want_ms,
                "raw_title": title,
                "raw_artist": artist,
            })


        used = set()
        decisions = []        # (row, track_id, score) already settled
        uncertain = []        # (row, [(track, score), ...]) needs a human

        # --- pass 1: strict, artist and title both strong ---
            # --- pass 1: strong title + corroborating duration ---
        for row in wanted:
            best, best_s = None, 0.0
            for cand in owned:
                if cand["id"] in used:
                    continue
                t = _ratio(row["title"], cand["title"])
                if row["title"] and (row["title"] in cand["title"] or cand["title"] in row["title"]):
                    t = max(t, 0.92)
                if t < STRICT_PASS:
                    continue
                if not _artist_ok(row["artist"], cand["artist"]): continue

                d = _duration_score(row["ms"], cand["ms"])
                if d is not None and d == 0.0:
                    continue                      # duration rules it out
                s = _base_score(row["title"], row["artist"], cand["title"],
                                cand["artist"], row["ms"], cand["ms"])
                if s > best_s:
                    best, best_s = cand, s
            if best is not None and best_s >= AUTO_ACCEPT:
                used.add(best["id"])
                decisions.append((row, best["id"], best_s))
            else:
                uncertain.append(row)

        # --- pass 2: loose scoring on what's left, with feedback memory ---
        still_uncertain = []
        for row in uncertain:
            fb = self.library.get_feedback(row["raw_title"], row["raw_artist"])
            scored = []
            for cand in owned:
                if cand["id"] in used:
                    continue
                s = _score(row["title"], row["artist"], cand["title"],
                        cand["artist"], row["ms"], cand["ms"],
                        feedback=fb, track_id=cand["id"])
                if s > 0.0:
                    scored.append((cand, s))
            scored.sort(key=lambda x: x[1], reverse=True)
            
            if scored and scored[0][1] >= AUTO_ACCEPT:
                used.add(scored[0][0]["id"])
                decisions.append((row, scored[0][0]["id"], scored[0][1]))
            else:
                still_uncertain.append((row, scored[:15]))

            if not scored or scored[0][1] < 0.5:
                print(f"[MISS] {row['raw_artist']} — {row['raw_title']}")
                print(f"       cleaned: {row['title']!r} / {row['artist']!r}  ms={row['ms']}")
                for cand, s in scored[:3]:
                    print(f"       {s:.2f}  {cand['title']!r} / {cand['artist']!r}  ms={cand['ms']}")



        # --- review the middle band ---
        if still_uncertain:
            dlg = MatchReviewDialog(still_uncertain, self)
            dlg.exec()
            for row, track_id, accepted in dlg.results:
                if track_id is not None:
                    self.library.add_feedback(
                        row["raw_title"], row["raw_artist"], track_id, accepted
                    )
                if accepted:
                    used.add(track_id)
                    decisions.append((row, track_id, 1.0))

        # --- write the playlist ---
        playlist_id = self.library.create_playlist(name.strip())
        matched = 0
        missing = []
        seen_rows = set()
        for row, track_id, _ in decisions:
            key = (row["raw_title"], row["raw_artist"])
            if key in seen_rows:
                continue
            seen_rows.add(key)
            self.library.add_to_playlist(playlist_id, track_id)
            matched += 1

        decided_keys = {(r["raw_title"], r["raw_artist"]) for r, _, _ in decisions}
        for row in wanted:
            if (row["raw_title"], row["raw_artist"]) not in decided_keys:
                missing.append(row["label"])

        self.load_playlist(playlist_id)

        msg = f"Added {matched} of {len(wanted)} tracks to “{name.strip()}”."
        if missing:
            preview = "\n".join(missing[:15])
            more = f"\n…and {len(missing) - 15} more" if len(missing) > 15 else ""
            msg += f"\n\nNot matched ({len(missing)}):\n{preview}{more}"
        QMessageBox.information(self, "Playlist Import", msg)

    
if __name__ == "__main__":
    app = QApplication(sys.argv)
    player = MusicPlayerWidget()
    player.show()
    sys.exit(app.exec())
