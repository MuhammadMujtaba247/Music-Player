# views/mini_top_view.py

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSlider
from PyQt6.QtCore import Qt, QPoint, QSize
from PyQt6.QtGui import QFontMetrics

def create_mini_top_page(player):
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.setContentsMargins(8, 4, 8, 6)  # Reduced top margin to pull header elements up
    layout.setSpacing(6)

    # 1. Top Header Row (Title/Artist + Window Controls)
    header_box = QHBoxLayout()
    header_box.setContentsMargins(0, 0, 0, 0)

    # Left-aligned Track Title and Artist Stack
    meta_box = QVBoxLayout()
    meta_box.setSpacing(0)
    
    player.mini_top_title = QLabel("No Song Selected")
    player.mini_top_title.setStyleSheet("font-size: 15px; font-weight: 800; letter-spacing: 0.5px;")
    player.mini_top_title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    player.mini_top_title.setFixedSize(160, 20)  # Fixed layout footprint with elision safety

    def set_elided_title(text):
        metrics = QFontMetrics(player.mini_top_title.font())
        elided = metrics.elidedText(text, Qt.TextElideMode.ElideRight, player.mini_top_title.width())
        player.mini_top_title.setText(elided)
        player.mini_top_title.setToolTip(text)

    player.set_mini_top_title_elided = set_elided_title

    player.mini_top_artist = QLabel("Unknown Artist")
    player.mini_top_artist.setStyleSheet("font-size: 11px; color: #8E8E93; font-weight: 600;")
    player.mini_top_artist.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

    meta_box.addWidget(player.mini_top_title)
    meta_box.addWidget(player.mini_top_artist)

    # Window Controls (Top Right) - Slightly larger and tighter to the top edge
    win_controls = QHBoxLayout()
    win_controls.setSpacing(1)
    win_controls.setAlignment(Qt.AlignmentFlag.AlignTop)

    player.mini_top_opt_btn = QPushButton()
    player.mini_top_opt_btn.setObjectName("headerButton")
    player.mini_top_opt_btn.setFixedSize(24, 24)
    player.mini_top_opt_btn.setIconSize(QSize(20, 20))
    player.mini_top_opt_btn.clicked.connect(lambda: player.view_menu.exec(player.mini_top_opt_btn.mapToGlobal(QPoint(0, player.mini_top_opt_btn.height()))))

    min_btn = QPushButton("─")
    min_btn.setObjectName("headerButton")
    min_btn.setFixedSize(24, 24)
    min_btn.setStyleSheet("font-size: 17px;")
    min_btn.clicked.connect(player.showMinimized)

    close_btn = QPushButton("✕")
    close_btn.setObjectName("headerButton")
    close_btn.setFixedSize(24, 24)
    close_btn.setStyleSheet("font-size: 17px;")
    close_btn.clicked.connect(player.close)

    win_controls.addWidget(player.mini_top_opt_btn)
    win_controls.addWidget(min_btn)
    win_controls.addWidget(close_btn)

    header_box.addLayout(meta_box, stretch=1)
    header_box.addLayout(win_controls)
    layout.addLayout(header_box)

    # 2. Timeline Progress Bar
    slider_box = QVBoxLayout()
    slider_box.setSpacing(4)

    player.mini_top_slider = QSlider(Qt.Orientation.Horizontal)
    player.mini_top_slider.setRange(0, 1000)
    player.mini_top_slider.sliderPressed.connect(player.on_slider_pressed)
    player.mini_top_slider.sliderReleased.connect(player.on_slider_released)
    player.mini_top_slider.sliderMoved.connect(player.on_slider_moved)
    slider_box.addWidget(player.mini_top_slider)

    time_box = QHBoxLayout()
    player.mini_top_time_current = QLabel("0:00")
    player.mini_top_time_current.setStyleSheet("font-size: 12px; color: #8E8E93;")
    player.mini_top_time_total = QLabel("-0:00")
    player.mini_top_time_total.setStyleSheet("font-size: 12px; color: #8E8E93;")

    time_box.addWidget(player.mini_top_time_current)
    time_box.addStretch()
    time_box.addWidget(player.mini_top_time_total)
    slider_box.addLayout(time_box)
    layout.addLayout(slider_box)

    # 3. Playback Controls Row (Centred on a straight horizontal line via AlignVCenter)
    controls = QHBoxLayout()
    controls.setContentsMargins(0, 0, 0, 0)
    controls.setAlignment(Qt.AlignmentFlag.AlignVCenter)

    player.mini_top_mode_btn = QPushButton()
    player.mini_top_mode_btn.setObjectName("iconButton")
    player.mini_top_mode_btn.setFixedSize(30, 30)
    player.mini_top_mode_btn.setIconSize(QSize(20, 20))
    player.mini_top_mode_btn.clicked.connect(player.cycle_play_mode)

    player.mini_top_prev_btn = QPushButton()
    player.mini_top_prev_btn.setObjectName("iconButton")
    player.mini_top_prev_btn.setFixedSize(36, 36)
    player.mini_top_prev_btn.setIconSize(QSize(24, 24))
    player.mini_top_prev_btn.clicked.connect(player.play_previous)

    player.mini_top_play = QPushButton()
    player.mini_top_play.setObjectName("accentButton")
    player.mini_top_play.setFixedSize(39, 39)
    player.mini_top_play.setIconSize(QSize(24, 24))
    player.mini_top_play.clicked.connect(player.toggle_playback)

    player.mini_top_next_btn = QPushButton()
    player.mini_top_next_btn.setObjectName("iconButton")
    player.mini_top_next_btn.setFixedSize(36, 36)
    player.mini_top_next_btn.setIconSize(QSize(24, 24))
    player.mini_top_next_btn.clicked.connect(player.play_next)

    player.mini_top_vol_btn = QPushButton()
    player.mini_top_vol_btn.setObjectName("iconButton")
    player.mini_top_vol_btn.setFixedSize(30, 30)
    player.mini_top_vol_btn.setIconSize(QSize(20, 20))
    player.mini_top_vol_btn.clicked.connect(player.toggle_volume_popup)

    controls.addWidget(player.mini_top_mode_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
    controls.addStretch()
    controls.addWidget(player.mini_top_prev_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
    controls.setSpacing(20)
    controls.addWidget(player.mini_top_play, alignment=Qt.AlignmentFlag.AlignVCenter)
    controls.addWidget(player.mini_top_next_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
    controls.addStretch()
    controls.addWidget(player.mini_top_vol_btn, alignment=Qt.AlignmentFlag.AlignVCenter)

    layout.addLayout(controls)

    return page