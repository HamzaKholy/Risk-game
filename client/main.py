# client/main.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QVBoxLayout, QLabel, QLineEdit, QPushButton,
                             QMessageBox, QFrame, QGraphicsDropShadowEffect)
from PyQt5.QtCore import Qt, pyqtSlot, QMetaObject
from PyQt5.QtGui import (QFont, QPainter, QColor, QLinearGradient, QBrush, QPen)
from client.network import NetworkClient
from client.game_window import GameWindow


class LoginBackground(QWidget):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor("#0a0a18"))
        grad.setColorAt(0.4, QColor("#14080e"))
        grad.setColorAt(0.7, QColor("#080f18"))
        grad.setColorAt(1.0, QColor("#0a140a"))
        painter.fillRect(self.rect(), QBrush(grad))

        painter.setPen(QPen(QColor(255, 255, 255, 6), 1))
        import math
        for ix in range(0, self.width(), 30):
            for iy in range(0, self.height(), 30):
                painter.drawPoint(ix, iy)

        painter.setPen(QPen(QColor("#d4af37"), 2))
        painter.drawRect(8, 8, self.width() - 16, self.height() - 16)
        painter.setPen(QPen(QColor("#6b4f10"), 1))
        painter.drawRect(12, 12, self.width() - 24, self.height() - 24)

        painter.setPen(QPen(QColor("#d4af37"), 2))
        orn = 28
        w, h = self.width(), self.height()

        painter.drawLine(8, 8, 8 + orn, 8)
        painter.drawLine(8, 8, 8, 8 + orn)
        painter.drawPoint(8 + orn + 4, 8)
        painter.drawPoint(8, 8 + orn + 4)

        painter.drawLine(w - 8, 8, w - 8 - orn, 8)
        painter.drawLine(w - 8, 8, w - 8, 8 + orn)
        painter.drawPoint(w - 8 - orn - 4, 8)
        painter.drawPoint(w - 8, 8 + orn + 4)

        painter.drawLine(8, h - 8, 8 + orn, h - 8)
        painter.drawLine(8, h - 8, 8, h - 8 - orn)

        painter.drawLine(w - 8, h - 8, w - 8 - orn, h - 8)
        painter.drawLine(w - 8, h - 8, w - 8, h - 8 - orn)

        mid_y = h // 2 - 60
        painter.setPen(QPen(QColor("#6b4f10"), 1))
        painter.drawLine(30, mid_y, w - 30, mid_y)
        painter.setPen(QPen(QColor("#d4af37"), 1))
        painter.drawLine(50, mid_y + 3, w - 50, mid_y + 3)


class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("⚔ RISK — Global Dominasyon")
        self.setFixedSize(560, 490)
        self.network = None
        self.pending_state = None
        self.init_ui()

    def init_ui(self):
        central = LoginBackground()
        self.setCentralWidget(central)
        layout = QVBoxLayout()
        layout.setSpacing(11)
        layout.setContentsMargins(65, 40, 65, 40)
        central.setLayout(layout)

        title = QLabel("⚔  R I S K  ⚔")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Georgia", 38, QFont.Bold))
        title.setStyleSheet("color: #d4af37; background: transparent; letter-spacing: 4px;")
        glow = QGraphicsDropShadowEffect()
        glow.setBlurRadius(28)
        glow.setColor(QColor("#d4af37"))
        glow.setOffset(0, 0)
        title.setGraphicsEffect(glow)
        layout.addWidget(title)

        subtitle = QLabel("G L O B A L  D O M İ N A S Y O N")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setFont(QFont("Georgia", 9))
        subtitle.setStyleSheet("color: #7a5c10; background: transparent; letter-spacing: 3px;")
        layout.addWidget(subtitle)

        layout.addSpacing(6)

        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setStyleSheet("background-color: #8b6914; border: none; max-height: 1px;")
        div.setFixedHeight(1)
        layout.addWidget(div)

        layout.addSpacing(6)

        name_lbl = QLabel("⚔  KOMUTAN ADINIZ")
        name_lbl.setFont(QFont("Georgia", 10, QFont.Bold))
        name_lbl.setStyleSheet("color: #d4af37; background: transparent; letter-spacing: 1px;")
        layout.addWidget(name_lbl)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Adınızı girin...")
        self.name_input.setFont(QFont("Georgia", 12))
        self.name_input.setFixedHeight(42)
        layout.addWidget(self.name_input)

        ip_lbl = QLabel("🌐  SUNUCU IP ADRESİ")
        ip_lbl.setFont(QFont("Georgia", 10, QFont.Bold))
        ip_lbl.setStyleSheet("color: #d4af37; background: transparent; letter-spacing: 1px;")
        layout.addWidget(ip_lbl)

        self.ip_input = QLineEdit()
        self.ip_input.setText("127.0.0.1")
        self.ip_input.setFont(QFont("Georgia", 12))
        self.ip_input.setFixedHeight(42)
        layout.addWidget(self.ip_input)

        layout.addSpacing(8)

        self.connect_btn = QPushButton("⚔   SAVAŞA GİR   ⚔")
        self.connect_btn.setFont(QFont("Georgia", 13, QFont.Bold))
        self.connect_btn.setFixedHeight(56)
        self.connect_btn.clicked.connect(self.connect_to_server)
        layout.addWidget(self.connect_btn)

        self.status_lbl = QLabel("")
        self.status_lbl.setAlignment(Qt.AlignCenter)
        self.status_lbl.setFont(QFont("Georgia", 9))
        self.status_lbl.setStyleSheet("color: #7a5c10; background: transparent;")
        layout.addWidget(self.status_lbl)

        self.setStyleSheet("""
            QMainWindow { background-color: #0a0a18; }
            QLineEdit {
                background-color: rgba(12, 6, 2, 210);
                color: #f0e0b0;
                border: 1px solid #8b6914;
                border-radius: 4px;
                padding: 8px 14px;
                selection-background-color: #8b6914;
            }
            QLineEdit:focus {
                border: 2px solid #d4af37;
                background-color: rgba(20, 10, 4, 230);
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #7a1a1a, stop:0.45 #a82828,
                    stop:0.55 #a82828, stop:1 #581010);
                color: #f0e0b0;
                border: 2px solid #d4af37;
                border-radius: 5px;
                letter-spacing: 2px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #9a2020, stop:0.45 #cc3030,
                    stop:0.55 #cc3030, stop:1 #7a1515);
                border: 2px solid #f0c040;
                color: white;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #501010, stop:1 #7a1a1a);
            }
            QPushButton:disabled {
                background: #1e1e1e;
                color: #555555;
                border: 1px solid #3a3a3a;
            }
        """)

    def connect_to_server(self):
        name = self.name_input.text().strip()
        ip   = self.ip_input.text().strip()

        if not name:
            QMessageBox.warning(self, "Hata", "Lütfen komutan adınızı girin!")
            return
        if not ip:
            QMessageBox.warning(self, "Hata", "Lütfen sunucu IP adresini girin!")
            return

        self.connect_btn.setText("Bağlanıyor...")
        self.connect_btn.setEnabled(False)
        self.status_lbl.setText("⏳  Sunucuya bağlanılıyor...")

        self.network = NetworkClient(ip)
        self.network.on_message = self.on_message_received

        success = self.network.connect(name)
        if success:
            self.connect_btn.setText("⏳  Rakip Bekleniyor...")
            self.status_lbl.setText("İkinci savaşçı katılmayı bekliyor...")
        else:
            QMessageBox.critical(self, "Hata", "Sunucuya bağlanılamadı!")
            self.connect_btn.setText("⚔   SAVAŞA GİR   ⚔")
            self.connect_btn.setEnabled(True)
            self.status_lbl.setText("")

    def on_message_received(self, msg):
        print(f"[MAIN] Message received: {msg.get('type')}")
        if msg["type"] == "state":
            self.pending_state = msg["state"]
            QMetaObject.invokeMethod(self, "open_game_window_safe",
                                     Qt.QueuedConnection)

    @pyqtSlot()
    def open_game_window_safe(self):
        if self.pending_state:
            player_name = self.name_input.text().strip()
            self.game_window = GameWindow(self.network,
                                          self.pending_state,
                                          player_name)
            self.game_window.show()
            self.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LoginWindow()
    window.show()
    sys.exit(app.exec_())
