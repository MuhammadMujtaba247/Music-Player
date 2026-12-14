# views/mini_bottom_view.py

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton, QSlider
from PyQt6.QtCore import Qt, QPoint, QSize
from PyQt6.QtGui import QFontMetrics

def create_mini_bottom_page(player):
    page = QWidget()
    
    layout = QHBoxLayout(page)
    layout.setContentsMargins(8, 2, 8, 2)
    layout.setSpacing(12)
    layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

    label_style = "font-size: 11.5px; color: #8E8E93;"

    # 1. Track Title with a strict fixed width and clean elision (...)
    meta_box = QHBoxLayout()
    meta_box.setSpacing(4)
    
    player.mini_bottom_title = QLabel("No Track Selected")
    player.mini_bottom_title.setStyleSheet("font-weight: bold; font-size: 12.5px;")
    player.mini_bottom_title.setFixedSize(140, 24)  
    
    def set_elided_title(text):
        metrics = QFontMetrics(player.mini_bottom_title.font())
        elided = metrics.elidedText(text, Qt.TextElideMode.ElideRight, player.mini_bottom_title.width())
        player.mini_bottom_title.setText(elided)
        player.mini_bottom_title.setToolTip(text)

    player.set_mini_bottom_title_elided = set_elided_title
    
    meta_box.addWidget(player.mini_bottom_title, alignment=Qt.AlignmentFlag.AlignVCenter)
    layout.addLayout(meta_box)

    # 2. Compact Progress Bar & Time Labels (with a max length limit on the slider)
    player.mini_bottom_time_current = QLabel("0:00")
    player.mini_bottom_time_current.setStyleSheet(label_style)
    layout.addWidget(player.mini_bottom_time_current, alignment=Qt.AlignmentFlag.AlignVCenter)

    player.mini_bottom_slider = QSlider(Qt.Orientation.Horizontal)
    player.mini_bottom_slider.setRange(0, 1000)
    player.mini_bottom_slider.setMinimumWidth(130)
    player.mini_bottom_slider.setMaximumWidth(200)  # Max length limit for the slider
    player.mini_bottom_slider.setFixedHeight(22)
    player.mini_bottom_slider.sliderPressed.connect(player.on_slider_pressed)
    player.mini_bottom_slider.sliderReleased.connect(player.on_slider_released)
    player.mini_bottom_slider.sliderMoved.connect(player.on_slider_moved)
    layout.addWidget(player.mini_bottom_slider, alignment=Qt.AlignmentFlag.AlignVCenter)

    player.mini_bottom_time_total = QLabel("0:00")
    player.mini_bottom_time_total.setStyleSheet(label_style)
    layout.addWidget(player.mini_bottom_time_total, alignment=Qt.AlignmentFlag.AlignVCenter)

    # 3. Playback Controls & Spacing
    controls = QHBoxLayout()
    controls.setContentsMargins(0, 0, 0, 0)
    controls.setSpacing(12)
    controls.setAlignment(Qt.AlignmentFlag.AlignVCenter)

    player.mini_bottom_mode_btn = QPushButton()
    player.mini_bottom_mode_btn.setObjectName("iconButton")
    player.mini_bottom_mode_btn.setFixedSize(30, 30)
    player.mini_bottom_mode_btn.setIconSize(QSize(20, 20))
    player.mini_bottom_mode_btn.clicked.connect(player.cycle_play_mode)

    player.mini_bottom_prev_btn = QPushButton()
    player.mini_bottom_prev_btn.setObjectName("iconButton")
    player.mini_bottom_prev_btn.setFixedSize(32, 32)
    player.mini_bottom_prev_btn.setIconSize(QSize(22, 22))
    player.mini_bottom_prev_btn.clicked.connect(player.play_previous)

    player.mini_bottom_play = QPushButton()
    player.mini_bottom_play.setObjectName("accentButton")
    player.mini_bottom_play.setFixedSize(32, 32)
    player.mini_bottom_play.setIconSize(QSize(22, 22))
    player.mini_bottom_play.setStyleSheet("border-radius: 8px;")
    player.mini_bottom_play.clicked.connect(player.toggle_playback)

    player.mini_bottom_next_btn = QPushButton()
    player.mini_bottom_next_btn.setObjectName("iconButton")
    player.mini_bottom_next_btn.setFixedSize(32, 32)
    player.mini_bottom_next_btn.setIconSize(QSize(22, 22))
    player.mini_bottom_next_btn.clicked.connect(player.play_next)

    player.mini_bottom_vol_btn = QPushButton()
    player.mini_bottom_vol_btn.setObjectName("iconButton")
    player.mini_bottom_vol_btn.setFixedSize(30, 30)
    player.mini_bottom_vol_btn.setIconSize(QSize(20, 20))
    player.mini_bottom_vol_btn.clicked.connect(player.toggle_volume_popup)

    controls.addWidget(player.mini_bottom_mode_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
    controls.addWidget(player.mini_bottom_prev_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
    
    controls.addSpacing(4)
    controls.addWidget(player.mini_bottom_play, alignment=Qt.AlignmentFlag.AlignVCenter)
    controls.addSpacing(4)
    
    controls.addWidget(player.mini_bottom_next_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
    controls.addWidget(player.mini_bottom_vol_btn, alignment=Qt.AlignmentFlag.AlignVCenter)

    layout.addLayout(controls)

    # 4. Window Controls
    win_controls = QHBoxLayout()
    win_controls.setContentsMargins(0, 0, 0, 0)
    win_controls.setSpacing(3)
    win_controls.setAlignment(Qt.AlignmentFlag.AlignVCenter)

    player.mini_bottom_opt_btn = QPushButton()
    player.mini_bottom_opt_btn.setObjectName("headerButton")
    player.mini_bottom_opt_btn.setFixedSize(24, 24)
    player.mini_bottom_opt_btn.setIconSize(QSize(20, 20))
    player.mini_bottom_opt_btn.clicked.connect(lambda: player.view_menu.exec(player.mini_bottom_opt_btn.mapToGlobal(QPoint(0, player.mini_bottom_opt_btn.height()))))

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

    win_controls.addWidget(player.mini_bottom_opt_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
    win_controls.addWidget(min_btn, alignment=Qt.AlignmentFlag.AlignVCenter)
    win_controls.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignVCenter)

    layout.addLayout(win_controls)

    return page