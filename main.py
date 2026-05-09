import sys
import os
import json
import socket
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QLineEdit, QFormLayout, QGroupBox, QTextEdit)
from PySide6.QtCore import QProcess, Qt, QUrl, QTimer
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWebSockets import QWebSocket

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("All-in-One Streaming Console")
        self.resize(1300, 768)

        # 시스템 상태 변수
        self.mediamtx_process = QProcess(self)
        self.api_process = QProcess(self)
        self.is_server_running = False

        self.websocket = QWebSocket()
        self.websocket.connected.connect(self.on_ws_connected)
        self.websocket.disconnected.connect(self.on_ws_disconnected)
        self.websocket.textMessageReceived.connect(self.on_ws_message)

        self.setup_ui()
        self.setup_media_player()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # 왼쪽: 설정 및 제어 패널
        control_panel = QWidget()
        control_panel.setFixedWidth(300)
        control_layout = QVBoxLayout(control_panel)

        # 1. 설정 그룹
        settings_group = QGroupBox("Server Settings")
        settings_layout = QFormLayout()

        self.mtx_path_input = QLineEdit(os.path.join("mediamtx", "mediamtx.exe"))
        self.rtmp_port_input = QLineEdit("1935")
        self.api_port_input = QLineEdit("8080")
        self.stream_key_input = QLineEdit("live/stream")

        self.btn_copy_rtmp = QPushButton("Copy RTMP URL")
        self.btn_copy_rtmp.clicked.connect(self.copy_rtmp_url)

        settings_layout.addRow("MediaMTX:", self.mtx_path_input)
        settings_layout.addRow("RTMP Port:", self.rtmp_port_input)
        settings_layout.addRow("API Port:", self.api_port_input)
        settings_layout.addRow("Stream Key:", self.stream_key_input)
        settings_layout.addRow("", self.btn_copy_rtmp)

        self.btn_copy_web = QPushButton("Copy Web URL")
        self.btn_copy_web.clicked.connect(self.copy_web_url)
        settings_layout.addRow("", self.btn_copy_web)
        
        settings_group.setLayout(settings_layout)

        # 2. 제어 버튼
        self.btn_toggle_server = QPushButton("Start Servers")
        self.btn_toggle_server.setMinimumHeight(50)
        self.btn_toggle_server.setStyleSheet("font-size: 16px; font-weight: bold; background-color: #4CAF50; color: white;")
        self.btn_toggle_server.clicked.connect(self.toggle_servers)

        # 3. 로그 창
        self.log_label = QLabel("Server stopped.")
        self.log_label.setWordWrap(True)
        self.log_label.setAlignment(Qt.AlignTop)
        
        control_layout.addWidget(settings_group)
        control_layout.addWidget(self.btn_toggle_server)
        control_layout.addWidget(self.log_label)
        control_layout.addStretch()

        # 중앙: 비디오 모니터링 패널
        monitor_panel = QWidget()
        monitor_layout = QVBoxLayout(monitor_panel)
        
        monitor_title = QLabel("Live Monitor")
        monitor_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        monitor_title.setAlignment(Qt.AlignCenter)
        
        self.video_widget = QVideoWidget()
        self.video_widget.setStyleSheet("background-color: black;")
        
        self.btn_play_monitor = QPushButton("Play Local Monitor Stream")
        self.btn_play_monitor.clicked.connect(self.play_monitor_stream)
        self.btn_play_monitor.setEnabled(False)

        monitor_layout.addWidget(monitor_title)
        monitor_layout.addWidget(self.video_widget, 1)
        monitor_layout.addWidget(self.btn_play_monitor)

        # 오른쪽: 관리자 채팅 패널
        chat_panel = QWidget()
        chat_panel.setFixedWidth(350)
        chat_layout = QVBoxLayout(chat_panel)
        
        chat_title = QLabel("Admin Live Chat")
        chat_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        chat_title.setAlignment(Qt.AlignCenter)
        
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet("background-color: #1e1e1e; color: #fff; font-size: 14px;")
        
        input_layout = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Admin message...")
        self.chat_input.returnPressed.connect(self.send_chat_message)
        self.chat_input.setEnabled(False)
        
        self.btn_send_chat = QPushButton("Send")
        self.btn_send_chat.clicked.connect(self.send_chat_message)
        self.btn_send_chat.setEnabled(False)
        
        input_layout.addWidget(self.chat_input)
        input_layout.addWidget(self.btn_send_chat)
        
        chat_layout.addWidget(chat_title)
        chat_layout.addWidget(self.chat_display, 1)
        chat_layout.addLayout(input_layout)

        main_layout.addWidget(control_panel)
        main_layout.addWidget(monitor_panel, 1)
        main_layout.addWidget(chat_panel)

    def copy_rtmp_url(self):
        port = self.rtmp_port_input.text()
        key = self.stream_key_input.text()
        ip = get_local_ip()
        url = f"rtmp://{ip}:{port}/{key}"
        QApplication.clipboard().setText(url)
        
        self.btn_copy_rtmp.setText("Copied!")
        QTimer.singleShot(2000, lambda: self.btn_copy_rtmp.setText("Copy RTMP URL"))
        
    def copy_web_url(self):
        port = self.api_port_input.text()
        ip = get_local_ip()
        url = f"http://{ip}:{port}"
        QApplication.clipboard().setText(url)
        
        self.btn_copy_web.setText("Copied!")
        QTimer.singleShot(2000, lambda: self.btn_copy_web.setText("Copy Web URL"))

    def setup_media_player(self):
        # 모니터링용 미디어 플레이어 설정
        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        
        # MUTE 설정 (핵심 요구사항: 하울링 방지)
        self.audio_output.setVolume(0.0)
        self.audio_output.setMuted(True)
        
        self.media_player.setAudioOutput(self.audio_output)
        self.media_player.setVideoOutput(self.video_widget)

    def toggle_servers(self):
        if not self.is_server_running:
            self.start_servers()
        else:
            self.stop_servers()

    def start_servers(self):
        mtx_path = self.mtx_path_input.text()
        api_port = self.api_port_input.text()

        # 1. MediaMTX 실행
        mtx_dir = os.path.dirname(os.path.abspath(mtx_path))
        self.mediamtx_process.setWorkingDirectory(mtx_dir if mtx_dir else ".")
        self.mediamtx_process.start(os.path.abspath(mtx_path))
        
        # 2. FastAPI 실행
        if getattr(sys, 'frozen', False):
            # PyInstaller 환경: sys.executable은 main.exe 자체를 가리킴
            self.api_process.start(sys.executable, ["--run-api", "--port", api_port])
        else:
            self.api_process.start(sys.executable, ["-m", "uvicorn", "backend.api:app", "--host", "0.0.0.0", "--port", api_port])

        self.is_server_running = True
        self.btn_toggle_server.setText("Stop Servers")
        self.btn_toggle_server.setStyleSheet("font-size: 16px; font-weight: bold; background-color: #f44336; color: white;")
        self.btn_play_monitor.setEnabled(True)
        self.log_label.setText("Servers running...\nMediaMTX: Active\nAPI: Port " + api_port)

        # Uvicorn 서버가 포트를 열 때까지 약 1초 대기 후 웹소켓 연결
        ws_url = f"ws://127.0.0.1:{api_port}/ws/chat"
        QTimer.singleShot(1000, lambda: self.websocket.open(QUrl(ws_url)))

    def stop_servers(self):
        self.media_player.stop()
        self.websocket.close()

        if self.mediamtx_process.state() == QProcess.Running:
            self.mediamtx_process.kill()
            self.mediamtx_process.waitForFinished()

        if self.api_process.state() == QProcess.Running:
            self.api_process.kill()
            self.api_process.waitForFinished()

        self.is_server_running = False
        self.btn_toggle_server.setText("Start Servers")
        self.btn_toggle_server.setStyleSheet("font-size: 16px; font-weight: bold; background-color: #4CAF50; color: white;")
        self.btn_play_monitor.setEnabled(False)
        self.log_label.setText("Servers stopped.")

    def play_monitor_stream(self):
        stream_key = self.stream_key_input.text()
        hls_url = f"http://localhost:8888/{stream_key}/index.m3u8"
        self.media_player.setSource(QUrl(hls_url))
        self.media_player.play()
        self.log_label.setText(f"Monitoring stream: {hls_url}\nAudio is MUTED.")

    def on_ws_connected(self):
        self.chat_display.append("<span style='color: #4CAF50;'>[System] Chat connected.</span>")
        self.chat_input.setEnabled(True)
        self.btn_send_chat.setEnabled(True)

    def on_ws_disconnected(self):
        self.chat_display.append("<span style='color: #f44336;'>[System] Chat disconnected.</span>")
        self.chat_input.setEnabled(False)
        self.btn_send_chat.setEnabled(False)

    def on_ws_message(self, message):
        try:
            data = json.loads(message)
            user = data.get("username", "Unknown")
            text = data.get("text", "")
            
            # 본인이 Admin인 경우, 또는 다른 사용자 여부에 따라 색상 지정
            if user == "Admin":
                self.chat_display.append(f"<span style='color: #FF5722; font-weight: bold;'>{user}:</span> {text}")
            elif user == "System":
                self.chat_display.append(f"<span style='color: #9E9E9E; font-style: italic;'>{user}: {text}</span>")
            else:
                self.chat_display.append(f"<span style='color: #2196F3; font-weight: bold;'>{user}:</span> {text}")
                
            # Scroll to bottom
            scrollbar = self.chat_display.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
        except json.JSONDecodeError:
            pass

    def send_chat_message(self):
        text = self.chat_input.text().strip()
        if not text:
            return
        
        payload = {
            "username": "Admin",
            "text": text
        }
        self.websocket.sendTextMessage(json.dumps(payload))
        self.chat_input.clear()

    def closeEvent(self, event):
        self.stop_servers()
        super().closeEvent(event)

if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()

    if "--run-api" in sys.argv:
        import uvicorn
        port_index = sys.argv.index("--port") + 1 if "--port" in sys.argv else -1
        port = int(sys.argv[port_index]) if port_index > 0 else 8080
        from backend.api import app
        uvicorn.run(app, host="0.0.0.0", port=port)
        sys.exit(0)

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
