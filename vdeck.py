import sys
import os
import sqlite3
import datetime
import re
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLineEdit, QPushButton, QListWidget, 
                             QLabel, QSlider, QStyle, QMessageBox, QComboBox, 
                             QProgressBar, QListWidgetItem, QCheckBox, QFrame, QSizePolicy)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtCore import Qt, QUrl, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QDragEnterEvent, QDropEvent, QDesktopServices, QAction

import yt_dlp

APP_NAME = "V-Deck"
DB_NAME = "vdeck_library.db"
DOWNLOAD_FOLDER = os.path.join(os.getcwd(), "V-Deck_Downloads")

if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS videos
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  title TEXT, 
                  file_path TEXT, 
                  thumb_path TEXT, 
                  duration TEXT,
                  created_at TIMESTAMP)''')
    conn.commit()
    conn.close()

class DownloadThread(QThread):
    progress_signal = pyqtSignal(int)
    status_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(dict)
    error_signal = pyqtSignal(str)

    def __init__(self, url, format_mode):
        super().__init__()
        self.url = url
        self.format_mode = format_mode

    def run(self):
        try:
            ydl_opts = {
                'outtmpl': os.path.join(DOWNLOAD_FOLDER, '%(title)s.%(ext)s'),
                'progress_hooks': [self.my_hook],
                'writethumbnail': True,
                'noplaylist': True,
                'quiet': True,
                'merge_output_format': 'mp4',
                'no_color': True,
            }

            if self.format_mode == 'audio':
                ydl_opts['format'] = 'bestaudio/best'
                ydl_opts['postprocessors'] = [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3',}]
            elif self.format_mode == '1080p':
                ydl_opts['format'] = 'bestvideo[height<=1080][vcodec^=avc]+bestaudio[ext=m4a]/best[ext=mp4]/best'
            else:
                ydl_opts['format'] = 'bestvideo[vcodec^=avc]+bestaudio[ext=m4a]/best[ext=mp4]/best'

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                self.status_signal.emit("Отримання даних...")
                info = ydl.extract_info(self.url, download=True)
                
                filename = ydl.prepare_filename(info)
                if self.format_mode == 'audio':
                    filename = os.path.splitext(filename)[0] + ".mp3"
                else:
                    if not os.path.exists(filename):
                        test_name = os.path.splitext(filename)[0] + ".mp4"
                        if os.path.exists(test_name): filename = test_name

                base_name = os.path.splitext(filename)[0]
                thumb_path = None
                for ext in ['.webp', '.jpg', '.png']:
                    if os.path.exists(base_name + ext):
                        thumb_path = base_name + ext
                        break
                
                video_data = {
                    'title': info.get('title', 'Unknown'),
                    'file_path': filename,
                    'thumb_path': thumb_path,
                    'duration': info.get('duration_string', '0:00')
                }
                self.finished_signal.emit(video_data)

        except Exception as e:
            self.error_signal.emit(str(e))

    def my_hook(self, d):
        if d['status'] == 'downloading':
            p = d.get('_percent_str', '0%').replace('%', '')
            clean_p = re.sub(r'\x1b\[[0-9;]*m', '', p)
            try:
                val = int(float(clean_p))
                self.progress_signal.emit(val)
                self.status_signal.emit(f"Завантаження: {val}%")
            except: pass
        elif d['status'] == 'finished':
            self.status_signal.emit("Обробка...")

class VideoListItem(QWidget):
    def __init__(self, title, duration, thumb_path):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        self.thumb_label = QLabel()
        self.thumb_label.setFixedSize(90, 50)
        self.thumb_label.setStyleSheet("background-color: #000; border: 1px solid #555;")
        self.thumb_label.setScaledContents(True)
        if thumb_path and os.path.exists(thumb_path):
            self.thumb_label.setPixmap(QPixmap(thumb_path))
        else:
            self.thumb_label.setText("No IMG")
            self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        text_layout = QVBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("font-weight: bold; font-size: 12px; color: white;")
        self.title_label.setWordWrap(True)
        
        self.duration_label = QLabel(duration)
        self.duration_label.setStyleSheet("color: #aaa; font-size: 10px;")
        
        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.duration_label)
        
        layout.addWidget(self.thumb_label)
        layout.addLayout(text_layout)

class ClickableVideoWidget(QVideoWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def mouseDoubleClickEvent(self, event):
        if self.parent_window:
            self.parent_window.toggle_fullscreen()

class VDeckApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v1.1")
        self.setGeometry(100, 100, 1200, 800)
        self.setAcceptDrops(True)

        init_db()
        self.is_fullscreen = False
        self.clipboard = QApplication.clipboard()
        self.last_clipboard_text = ""

        self.init_ui()
        self.setup_player()
        self.apply_styles()
        self.load_videos_from_db()

        self.clipboard.dataChanged.connect(self.check_clipboard)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        top_panel = QFrame()
        top_panel.setObjectName("TopPanel")
        top_layout = QHBoxLayout(top_panel)

        self.logo_label = QLabel("V-DECK")
        self.logo_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #0078d7; margin-right: 15px;")
        
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Вставте посилання або перетягніть сюди...")
        
        self.format_combo = QComboBox()
        self.format_combo.addItems(["Auto (Best)", "1080p", "Audio (MP3)"])
        self.format_combo.setFixedWidth(120)

        self.download_btn = QPushButton("Скачати")
        self.download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.download_btn.clicked.connect(self.start_download)

        self.monitor_check = QCheckBox("Буфер")
        
        top_layout.addWidget(self.logo_label)
        top_layout.addWidget(self.url_input)
        top_layout.addWidget(self.format_combo)
        top_layout.addWidget(self.download_btn)
        top_layout.addWidget(self.monitor_check)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("border: 0px; background: #222; QProgressBar::chunk { background: #0078d7; }")

        content_layout = QHBoxLayout()
        content_layout.setSpacing(0)
        
        list_container = QWidget()
        list_layout = QVBoxLayout(list_container)
        list_layout.setContentsMargins(5, 5, 5, 5)
        
        self.video_list = QListWidget()
        self.video_list.itemClicked.connect(self.play_selected_video)
        
        buttons_layout = QHBoxLayout()
        
        self.folder_btn = QPushButton("📂 Папка")
        self.folder_btn.setToolTip("Відкрити папку завантажень")
        self.folder_btn.clicked.connect(self.open_downloads_folder)
        self.folder_btn.setStyleSheet("""
            QPushButton { background-color: #444; color: white; }
            QPushButton:hover { background-color: #555; }
        """)

        self.delete_btn = QPushButton("🗑 Видалити")
        self.delete_btn.setStyleSheet("""
            QPushButton { background-color: #a32a2a; color: white; }
            QPushButton:hover { background-color: #c9302c; }
        """)
        self.delete_btn.clicked.connect(self.delete_video)

        buttons_layout.addWidget(self.folder_btn)
        buttons_layout.addWidget(self.delete_btn)
        
        list_layout.addWidget(self.video_list)
        list_layout.addLayout(buttons_layout)

        player_container = QWidget()
        player_layout = QVBoxLayout(player_container)
        player_layout.setContentsMargins(0, 0, 0, 0)
        player_layout.setSpacing(0)

        self.video_widget = ClickableVideoWidget(self)
        self.video_widget.setStyleSheet("background-color: black;")
        
        controls_panel = QFrame()
        controls_panel.setObjectName("Controls")
        controls_panel.setFixedHeight(50)
        controls_layout = QHBoxLayout(controls_panel)
        controls_layout.setContentsMargins(10, 5, 10, 5)

        self.play_btn = QPushButton("▶")
        self.play_btn.setFixedSize(35, 30)
        self.play_btn.clicked.connect(self.toggle_video)

        self.position_slider = QSlider(Qt.Orientation.Horizontal)
        self.position_slider.setRange(0, 0)
        self.position_slider.sliderMoved.connect(self.set_position)

        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(70)
        self.volume_slider.setFixedWidth(80)
        self.volume_slider.valueChanged.connect(self.set_volume)

        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["x1.0", "x1.25", "x1.5", "x2.0"])
        self.speed_combo.setFixedWidth(60)
        self.speed_combo.currentTextChanged.connect(self.set_speed)

        controls_layout.addWidget(self.play_btn)
        controls_layout.addWidget(self.position_slider)
        controls_layout.addWidget(QLabel("🔊"))
        controls_layout.addWidget(self.volume_slider)
        controls_layout.addWidget(self.speed_combo)

        player_layout.addWidget(self.video_widget)
        player_layout.addWidget(controls_panel)

        content_layout.addWidget(list_container, 1) 
        content_layout.addWidget(player_container, 3)

        main_layout.addWidget(top_panel)
        main_layout.addWidget(self.progress_bar)
        main_layout.addLayout(content_layout)
        
        self.status_label = QLabel("Готовий")
        self.status_label.setStyleSheet("padding: 2px 5px; color: #777; font-size: 10px;")
        main_layout.addWidget(self.status_label)

    def setup_player(self):
        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        self.media_player.setVideoOutput(self.video_widget)
        self.audio_output.setVolume(0.7)
        
        self.media_player.playbackStateChanged.connect(self.media_state_changed)
        self.media_player.positionChanged.connect(self.position_changed)
        self.media_player.durationChanged.connect(self.duration_changed)
        self.media_player.errorOccurred.connect(self.handle_player_error)

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #121212; color: #e0e0e0; }
            QFrame#TopPanel { background-color: #1e1e1e; border-bottom: 1px solid #333; }
            QFrame#Controls { background-color: #1e1e1e; border-top: 1px solid #333; }
            QLineEdit { padding: 6px; border-radius: 4px; background: #2c2c2c; color: white; border: 1px solid #444; }
            QComboBox { padding: 4px; background: #2c2c2c; color: white; border: 1px solid #444; }
            QListWidget { background: #181818; border: none; border-right: 1px solid #333; outline: none; }
            QListWidget::item { border-bottom: 1px solid #222; }
            QListWidget::item:selected { background: #2a2a2a; border-left: 3px solid #0078d7; }
            QPushButton { background: #0078d7; color: white; border-radius: 4px; border: none; font-weight: bold; padding: 6px; }
            QPushButton:hover { background: #0099ff; }
            QSlider::groove:horizontal { border: 1px solid #444; height: 4px; background: #333; border-radius: 2px; }
            QSlider::handle:horizontal { background: #0078d7; width: 12px; margin: -4px 0; border-radius: 6px; }
        """)

    def start_download(self, url=None):
        target_url = url if isinstance(url, str) else self.url_input.text()
        if not target_url: return

        mode_map = {"Auto (Best)": "best", "1080p": "1080p", "Audio (MP3)": "audio"}
        mode = mode_map.get(self.format_combo.currentText(), "best")

        self.download_btn.setEnabled(False)
        self.url_input.setEnabled(False)
        self.status_label.setText("Ініціалізація...")
        
        self.thread = DownloadThread(target_url, mode)
        self.thread.progress_signal.connect(self.progress_bar.setValue)
        self.thread.status_signal.connect(self.status_label.setText)
        self.thread.finished_signal.connect(self.download_finished)
        self.thread.error_signal.connect(self.download_error)
        self.thread.start()

    def download_finished(self, data):
        self.download_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        self.url_input.clear()
        self.progress_bar.setValue(0)
        self.status_label.setText("Готовий")
        
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO videos (title, file_path, thumb_path, duration, created_at) VALUES (?, ?, ?, ?, ?)",
                  (data['title'], data['file_path'], data['thumb_path'], data['duration'], datetime.datetime.now()))
        conn.commit()
        conn.close()
        self.load_videos_from_db()
        QMessageBox.information(self, "V-Deck", f"Завантажено:\n{data['title']}")

    def download_error(self, err):
        self.download_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        self.status_label.setText("Помилка")
        QMessageBox.critical(self, "Error", str(err))

    def load_videos_from_db(self):
        self.video_list.clear()
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT id, title, duration, thumb_path, file_path FROM videos ORDER BY id DESC")
        rows = c.fetchall()
        conn.close()

        for row in rows:
            vid_id, title, duration, thumb, path = row
            if not os.path.exists(path): continue
            
            item = QListWidgetItem(self.video_list)
            item.setSizeHint(QSize(280, 60))
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setData(Qt.ItemDataRole.UserRole + 1, vid_id)
            
            widget = VideoListItem(title, duration, thumb)
            self.video_list.setItemWidget(item, widget)

    def open_downloads_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(DOWNLOAD_FOLDER))

    def delete_video(self):
        row = self.video_list.currentRow()
        if row < 0: return
        item = self.video_list.item(row)
        vid_id = item.data(Qt.ItemDataRole.UserRole + 1)
        path = item.data(Qt.ItemDataRole.UserRole)
        
        if QMessageBox.question(self, 'V-Deck', "Видалити файл назавжди?") == QMessageBox.StandardButton.Yes:
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            c.execute("DELETE FROM videos WHERE id=?", (vid_id,))
            conn.commit()
            conn.close()
            if os.path.exists(path):
                try: os.remove(path)
                except: pass
            self.load_videos_from_db()

    def play_selected_video(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)
        self.media_player.setSource(QUrl.fromLocalFile(path))
        self.media_player.play()

    def toggle_video(self):
        if self.media_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.media_player.pause()
        else:
            self.media_player.play()

    def media_state_changed(self, state):
        self.play_btn.setText("⏸" if state == QMediaPlayer.PlaybackState.PlayingState else "▶")

    def position_changed(self, position):
        if not self.position_slider.isSliderDown():
            self.position_slider.setValue(position)

    def duration_changed(self, duration):
        self.position_slider.setRange(0, duration)

    def set_position(self, position):
        self.media_player.setPosition(position)

    def set_volume(self, volume):
        self.audio_output.setVolume(volume / 100)

    def set_speed(self, speed_text):
        self.media_player.setPlaybackRate(float(speed_text.replace('x', '')))

    def handle_player_error(self):
        self.play_btn.setEnabled(False)
        self.status_label.setText("Помилка відтворення")

    def toggle_fullscreen(self):
        if not self.is_fullscreen:
            self.video_widget.setWindowFlags(Qt.WindowType.Window)
            self.video_widget.showFullScreen()
            self.is_fullscreen = True
        else:
            self.video_widget.setWindowFlags(Qt.WindowType.Widget)
            self.is_fullscreen = False
            self.video_widget.showNormal()

    def check_clipboard(self):
        if not self.monitor_check.isChecked(): return
        text = self.clipboard.text()
        if text == self.last_clipboard_text: return
        self.last_clipboard_text = text

        if "youtube.com/watch" in text or "youtu.be/" in text:
            if QMessageBox.question(self, "V-Deck", f"Знайдено посилання. Скачати?\n{text[:40]}...") == QMessageBox.StandardButton.Yes:
                self.url_input.setText(text)
                self.start_download(text)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasText(): event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        text = event.mimeData().text()
        if "http" in text:
            self.url_input.setText(text)
            self.start_download(text)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = VDeckApp()
    window.show()
    sys.exit(app.exec())