# views/full_view.py

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSlider,
    QListWidget, QAbstractItemView, QMenu, QScrollArea, QFrame, QSizePolicy, QComboBox
)
from PyQt6.QtCore import Qt, QPoint, QSize
from PyQt6.QtGui import QPixmap, QColor


def _rounded_cover(widget, size):
    """Give a QLabel the Spotify look: rounded corners, no visible frame."""
    widget.setFixedSize(size, size)
    widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
    widget.setStyleSheet(
        f"background-color: #282828; border-radius: 6px; color: #b3b3b3;"
        f" font-size: 11px;"
    )


def _section_label(text):
    lbl = QLabel(text)
    lbl.setStyleSheet(
        "color: #ffffff; font-size: 16px; font-weight: 700; border: none;"
    )
    return lbl


def create_full_page(player):
    page = QWidget()
    page.setObjectName("fullPage")

    root = QHBoxLayout(page)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(8)

    # =====================================================================
    #  LEFT COLUMN  —  library sidebar (saved playlists, no dropdown)
    # =====================================================================
    sidebar = QFrame()
    sidebar.setObjectName("sidebar")
    sidebar.setFixedWidth(240)
    side_layout = QVBoxLayout(sidebar)
    side_layout.setContentsMargins(12, 12, 12, 12)
    side_layout.setSpacing(10)

    # --- Your Library header + new playlist button ---
    lib_header = QHBoxLayout()
    lib_header.setSpacing(6)
    lib_title = QLabel("Your Library")
    lib_title.setStyleSheet("color: #ffffff; font-size: 15px; font-weight: 700; border: none;")
    player.full_new_pl_btn = QPushButton("+")
    player.full_new_pl_btn.setObjectName("sidebarIconButton")
    player.full_new_pl_btn.setFixedSize(28, 28)
    player.full_new_pl_btn.setToolTip("New playlist")
    player.full_new_pl_btn.clicked.connect(player.prompt_new_playlist)

    lib_header.addWidget(lib_title)
    lib_header.addStretch()
    lib_header.addWidget(player.full_new_pl_btn)
    side_layout.addLayout(lib_header)

    # --- filter chips row (Playlists / By you) ---
    chips = QHBoxLayout()
    chips.setSpacing(6)
    for text in ("Playlists", "By you"):
        chip = QPushButton(text)
        chip.setObjectName("chipButton")
        chip.setFixedHeight(24)
        chips.addWidget(chip)
    chips.addStretch()
    side_layout.addLayout(chips)

    # --- saved playlists list ---
    player.full_playlist_list = QListWidget()
    player.full_playlist_list.setObjectName("sidebarList")
    player.full_playlist_list.setSpacing(2)
    player.full_playlist_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    player.full_playlist_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    player.full_playlist_list.customContextMenuRequested.connect(player.show_sidebar_menu)
    player.full_playlist_list.itemClicked.connect(player.on_sidebar_playlist_clicked)
    side_layout.addWidget(player.full_playlist_list, stretch=1)

    # --- import button at the bottom of the sidebar ---
    player.full_load_btn = QPushButton("Open Folder")
    player.full_load_btn.setObjectName("headerButton")
    player.full_load_btn.setIconSize(QSize(16, 16))
    player.full_load_btn.clicked.connect(player.load_folder)
    side_layout.addWidget(player.full_load_btn)

    root.addWidget(sidebar)

    # =====================================================================
    #  CENTER COLUMN  —  now playing + tracklist
    # =====================================================================
    center = QFrame()
    center.setObjectName("centerPanel")
    center_layout = QVBoxLayout(center)
    center_layout.setContentsMargins(16, 12, 16, 12)
    center_layout.setSpacing(10)

    # --- top bar: playlist name + count + window controls ---
    top = QHBoxLayout()
    top.setSpacing(8)

    player.full_playlist_label = QLabel("Dance")
    player.full_playlist_label.setStyleSheet(
        "color: #ffffff; font-size: 22px; font-weight: 800; border: none;"
    )
    player.full_playlist_count = QLabel("0 tracks")
    player.full_playlist_count.setStyleSheet(
        "color: #b3b3b3; font-size: 12px; border: none;"
    )

    player.full_opt_btn = QPushButton("")
    player.full_opt_btn.setObjectName("headerButton")
    player.full_opt_btn.setFixedSize(26, 26)
    player.full_opt_btn.setIconSize(QSize(16, 16))
    player.full_opt_btn.clicked.connect(
        lambda: player.view_menu.exec(
            player.full_opt_btn.mapToGlobal(QPoint(0, player.full_opt_btn.height()))
        )
    )

    min_btn = QPushButton("─")
    min_btn.setObjectName("headerButton")
    min_btn.setFixedSize(24, 24)
    min_btn.clicked.connect(player.showMinimized)

    close_btn = QPushButton("✕")
    close_btn.setObjectName("headerButton")
    close_btn.setFixedSize(24, 24)
    close_btn.clicked.connect(player.close)

    top.addWidget(player.full_playlist_label)
    top.addWidget(player.full_playlist_count)
    top.addStretch()
    top.addWidget(player.full_opt_btn)
    top.addWidget(min_btn)
    top.addWidget(close_btn)
    center_layout.addLayout(top)

    # --- now playing row: cover + title/artist + transport ---
    now_row = QHBoxLayout()
    now_row.setSpacing(14)

    player.full_cover = QLabel("No Cover")
    _rounded_cover(player.full_cover, 128)
    now_row.addWidget(player.full_cover)

    meta_col = QVBoxLayout()
    meta_col.setSpacing(4)
    meta_col.addStretch()
    player.full_title = QLabel("No Song Selected")
    player.full_title.setStyleSheet(
        "color: #ffffff; font-size: 18px; font-weight: 700; border: none;"
    )
    player.full_artist = QLabel("Unknown Artist")
    player.full_artist.setStyleSheet(
        "color: #b3b3b3; font-size: 13px; border: none;"
    )
    meta_col.addWidget(player.full_title)
    meta_col.addWidget(player.full_artist)
    meta_col.addStretch()
    now_row.addLayout(meta_col, stretch=1)

    # transport cluster
    transport = QHBoxLayout()
    transport.setSpacing(10)

    player.full_mode_btn = QPushButton()
    player.full_mode_btn.setObjectName("iconButton")
    player.full_mode_btn.setFixedSize(32, 32)
    player.full_mode_btn.setIconSize(QSize(20, 20))
    player.full_mode_btn.clicked.connect(player.cycle_play_mode)

    player.full_prev_btn = QPushButton()
    player.full_prev_btn.setObjectName("iconButton")
    player.full_prev_btn.setFixedSize(36, 36)
    player.full_prev_btn.setIconSize(QSize(24, 24))
    player.full_prev_btn.clicked.connect(player.play_previous)

    player.full_play = QPushButton()
    player.full_play.setObjectName("accentButton")
    player.full_play.setFixedSize(44, 44)
    player.full_play.setIconSize(QSize(24, 24))
    player.full_play.clicked.connect(player.toggle_playback)

    player.full_next_btn = QPushButton()
    player.full_next_btn.setObjectName("iconButton")
    player.full_next_btn.setFixedSize(36, 36)
    player.full_next_btn.setIconSize(QSize(24, 24))
    player.full_next_btn.clicked.connect(player.play_next)

    player.full_vol_btn = QPushButton()
    player.full_vol_btn.setObjectName("iconButton")
    player.full_vol_btn.setFixedSize(32, 32)
    player.full_vol_btn.setIconSize(QSize(20, 20))
    player.full_vol_btn.clicked.connect(player.toggle_volume_popup)

    transport.addWidget(player.full_mode_btn)
    transport.addWidget(player.full_prev_btn)
    transport.addWidget(player.full_play)
    transport.addWidget(player.full_next_btn)
    transport.addWidget(player.full_vol_btn)
    now_row.addLayout(transport)

    center_layout.addLayout(now_row)

    # --- seek bar ---
    slider_box = QVBoxLayout()
    slider_box.setSpacing(2)
    player.full_slider = QSlider(Qt.Orientation.Horizontal)
    player.full_slider.setRange(0, 1000)
    player.full_slider.sliderPressed.connect(player.on_slider_pressed)
    player.full_slider.sliderReleased.connect(player.on_slider_released)
    player.full_slider.sliderMoved.connect(player.on_slider_moved)
    slider_box.addWidget(player.full_slider)

    time_box = QHBoxLayout()
    player.full_time_current = QLabel("0:00")
    player.full_time_current.setStyleSheet("font-size: 11px; color: #b3b3b3; border: none;")
    player.full_time_total = QLabel("0:00")
    player.full_time_total.setStyleSheet("font-size: 11px; color: #b3b3b3; border: none;")
    time_box.addWidget(player.full_time_current)
    time_box.addStretch()
    time_box.addWidget(player.full_time_total)
    slider_box.addLayout(time_box)
    center_layout.addLayout(slider_box)

    # --- tracklist header row ---
    list_head = QHBoxLayout()
    list_head.setSpacing(10)
    for text, width in (("#", 24), ("Title", 0), ("Album", 150), ("⏱", 40)):
        h = QLabel(text)
        h.setStyleSheet("color: #b3b3b3; font-size: 11px; border: none;")
        if width:
            h.setFixedWidth(width)
        if text == "Title":
            list_head.addWidget(h, stretch=1)
        else:
            list_head.addWidget(h)
    center_layout.addLayout(list_head)

    # --- tracklist ---
    player.full_playlist = QListWidget()
    player.full_playlist.setObjectName("playlistWidget")
    player.full_playlist.setMinimumHeight(150)
    player.full_playlist.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    player.full_playlist.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
    player.full_playlist.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    player.full_playlist.itemDoubleClicked.connect(player.play_selected_item)
    player.full_playlist.customContextMenuRequested.connect(player.show_playlist_menu)
    player.full_playlist.model().rowsMoved.connect(player.on_playlist_reordered)
    center_layout.addWidget(player.full_playlist, stretch=1)

    # --- bottom row ---
    bottom = QHBoxLayout()
    bottom.setSpacing(6)
    player.full_add_btn = QPushButton("+ Add")
    player.full_add_btn.setObjectName("headerButton")
    player.full_add_btn.setFixedHeight(26)
    player.full_add_btn.setToolTip("Add files to playlist")
    player.full_add_btn.clicked.connect(player.add_files_to_playlist)

    player.full_import_btn = QPushButton("Import CSV")
    player.full_import_btn.setObjectName("headerButton")
    player.full_import_btn.setToolTip("Import a playlist from an Exportify CSV")
    player.full_import_btn.clicked.connect(player.import_playlist_from_csv)
    bottom.addWidget(player.full_import_btn)


    player.full_edit_btn = QPushButton("Edit Metadata")
    player.full_edit_btn.setObjectName("headerButton")
    player.full_edit_btn.setIconSize(QSize(16, 16))
    player.full_edit_btn.clicked.connect(player.open_metadata_editor)

    player.full_remove_btn = QPushButton("Remove")
    player.full_remove_btn.setObjectName("headerButton")
    player.full_remove_btn.clicked.connect(player.remove_selected_from_playlist)

    player.full_clear_btn = QPushButton("Clear")
    player.full_clear_btn.setObjectName("headerButton")
    player.full_clear_btn.setFixedHeight(26)
    player.full_clear_btn.clicked.connect(player.clear_playlist)

    bottom.addWidget(player.full_add_btn)
    bottom.addWidget(player.full_edit_btn)
    bottom.addWidget(player.full_remove_btn)
    bottom.addStretch()
    bottom.addWidget(player.full_clear_btn)
    center_layout.addLayout(bottom)

    root.addWidget(center, stretch=1)

    # =====================================================================
    #  RIGHT COLUMN  —  now playing panel: cover, title, artist, next in queue
    # =====================================================================
    right = QFrame()
    right.setObjectName("rightPanel")
    right.setFixedWidth(280)
    right_layout = QVBoxLayout(right)
    right_layout.setContentsMargins(16, 14, 16, 14)
    right_layout.setSpacing(14)

    right_head = QLabel("Now Playing")
    right_head.setStyleSheet("color: #ffffff; font-size: 15px; font-weight: 700; border: none;")
    right_layout.addWidget(right_head)

    # big cover
    player.side_cover = QLabel("No Cover")
    _rounded_cover(player.side_cover, 220)
    right_layout.addWidget(player.side_cover, alignment=Qt.AlignmentFlag.AlignHCenter)

    # title + artist
    player.side_title = QLabel("No Song Selected")
    player.side_title.setWordWrap(True)
    player.side_title.setStyleSheet(
        "color: #ffffff; font-size: 20px; font-weight: 800; border: none;"
    )
    player.side_artist = QLabel("Unknown Artist")
    player.side_artist.setWordWrap(True)
    player.side_artist.setStyleSheet("color: #b3b3b3; font-size: 13px; border: none;")
    right_layout.addWidget(player.side_title)
    right_layout.addWidget(player.side_artist)

    # divider
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet("color: #2a2a2a; background-color: #2a2a2a; max-height: 1px; border: none;")
    right_layout.addWidget(line)

    # next in queue
    queue_head = QHBoxLayout()
    q_lbl = QLabel("Next in queue")
    q_lbl.setStyleSheet("color: #ffffff; font-size: 14px; font-weight: 700; border: none;")
    player.queue_open_btn = QPushButton("Open queue")
    player.queue_open_btn.setObjectName("linkButton")
    player.queue_open_btn.setFixedHeight(22)
    player.queue_open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    player.queue_open_btn.clicked.connect(player.show_queue_popup)
    queue_head.addWidget(q_lbl)
    queue_head.addStretch()
    queue_head.addWidget(player.queue_open_btn)
    right_layout.addLayout(queue_head)

    # next track card
    player.next_card = QFrame()
    player.next_card.setObjectName("nextCard")
    next_layout = QHBoxLayout(player.next_card)
    next_layout.setContentsMargins(8, 8, 8, 8)
    next_layout.setSpacing(10)

    player.next_cover = QLabel("♪")
    _rounded_cover(player.next_cover, 48)
    next_layout.addWidget(player.next_cover)

    next_meta = QVBoxLayout()
    next_meta.setSpacing(2)
    next_meta.addStretch()
    player.next_title = QLabel("Nothing queued")
    player.next_title.setStyleSheet(
        "color: #ffffff; font-size: 13px; font-weight: 700; border: none;"
    )
    player.next_artist = QLabel("")
    player.next_artist.setStyleSheet("color: #b3b3b3; font-size: 11px; border: none;")
    next_meta.addWidget(player.next_title)
    next_meta.addWidget(player.next_artist)
    next_meta.addStretch()
    next_layout.addLayout(next_meta, stretch=1)

    right_layout.addWidget(player.next_card)
    right_layout.addStretch()

    root.addWidget(right)

    # --- keep mini views from inheriting the new widgets ---
    page.setStyleSheet("")

    return page
