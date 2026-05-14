import sys
import os
import math
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QMessageBox, QSpinBox,
                             QGroupBox, QTextEdit, QFrame, QScrollArea,
                             QGraphicsDropShadowEffect, QSizePolicy)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QPoint, QRect
from PyQt5.QtGui import (QFont, QPainter, QColor, QPen, QBrush,
                         QLinearGradient, QRadialGradient, QPolygon,
                         QFontMetrics)
from shared.game_logic import TERRITORIES, CONTINENT_TERRITORIES


class GameSignals(QObject):
    state_updated = pyqtSignal(dict)
    attack_result = pyqtSignal(dict)
    game_over     = pyqtSignal(str)


PLAYER_COLORS = ["#e74c3c", "#3498db"]

CONTINENT_COLORS = {
    "Kuzey": "#7d3c98",
    "Güney": "#1e8449",
    "Batı":  "#d35400",
    "Doğu":  "#1a5276",
}

CONTINENT_BG = {
    "Kuzey": (125, 60, 152, 52),
    "Güney": ( 30, 132, 73, 52),
    "Batı":  (211,  84,  0, 52),
    "Doğu":  ( 26,  82, 118, 52),
}

CONTINENT_BONUS = {"Kuzey": 3, "Güney": 2, "Batı": 3, "Doğu": 3}

TERRITORY_POSITIONS = {
    "K2": (370,  85),
    "K1": (498, 105),
    "K3": (418, 195),
    "K4": (472, 278),

    "G1": (428, 415),
    "G2": (545, 458),
    "G3": (398, 535),
    "G4": (545, 535),

    "B2": (125, 125),
    "B1": (175, 270),
    "B5": ( 82, 312),
    "B3": (162, 390),
    "B4": (128, 490),

    "D2": (685, 125),
    "D1": (635, 270),
    "D5": (738, 312),
    "D3": (645, 390),
    "D4": (685, 490),
}


CONTINENT_REGIONS = {
    "Kuzey": [(310,  48), (618,  48), (568, 325), (358, 325)],
    "Güney": [(355, 378), (598, 378), (598, 585), (348, 585)],
    "Batı":  [( 42,  82), (228,  82), (228, 550),  (42, 550)],
    "Doğu":  [(588,  82), (778,  82), (778, 550), (588, 550)],
}


CONTINENT_LABEL_POS = {
    "Kuzey": (465,  32),
    "Güney": (465, 610),
    "Batı":  ( 32, 310),
    "Doğu":  (748, 310),
}


TERRITORY_ICONS = {
    "Ovası":   "○",
    "Dağları": "▲",
    "Ormanı":  "✦",
    "Limanı":  "⚓",
    "Kalesi":  "⬡",
}

HEX_R = 38 




def hex_polygon(cx: int, cy: int, r: int) -> QPolygon:
    pts = []
    for i in range(6):
        angle = math.pi / 3 * i
        pts.append(QPoint(int(cx + r * math.cos(angle)),
                          int(cy + r * math.sin(angle))))
    return QPolygon(pts)


def territory_icon(name: str) -> str:
    for key, icon in TERRITORY_ICONS.items():
        if key in name:
            return icon
    return "○"



class DiceWidget(QWidget):
    _DOT_POSITIONS = {
        1: [(0.50, 0.50)],
        2: [(0.30, 0.30), (0.70, 0.70)],
        3: [(0.30, 0.30), (0.50, 0.50), (0.70, 0.70)],
        4: [(0.30, 0.30), (0.70, 0.30), (0.30, 0.70), (0.70, 0.70)],
        5: [(0.30, 0.30), (0.70, 0.30), (0.50, 0.50),
            (0.30, 0.70), (0.70, 0.70)],
        6: [(0.30, 0.25), (0.70, 0.25), (0.30, 0.50),
            (0.70, 0.50), (0.30, 0.75), (0.70, 0.75)],
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rolls    = []
        self.die_color = QColor("#c0392b")
        self.setFixedHeight(56)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_rolls(self, rolls, color="#c0392b"):
        self.rolls     = list(rolls)
        self.die_color = QColor(color)
        self.update()

    def paintEvent(self, event):
        if not self.rolls:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        die_size = 42
        spacing  = 6
        total_w  = len(self.rolls) * (die_size + spacing) - spacing
        sx = max(0, (self.width() - total_w) // 2)
        sy = (self.height() - die_size) // 2

        for i, val in enumerate(self.rolls):
            self._draw_die(painter, sx + i * (die_size + spacing), sy, die_size, val)

    def _draw_die(self, painter, x, y, size, value):
        painter.setBrush(QBrush(QColor("#f5ead0")))
        painter.setPen(QPen(self.die_color.darker(160), 2))
        painter.drawRoundedRect(x, y, size, size, 7, 7)

        painter.setBrush(QBrush(self.die_color))
        painter.setPen(Qt.NoPen)
        dot_r = max(3, size // 9)
        for rx, ry in self._DOT_POSITIONS.get(value, []):
            dx = int(x + rx * size)
            dy = int(y + ry * size)
            painter.drawEllipse(dx - dot_r, dy - dot_r, dot_r * 2, dot_r * 2)


class MapWidget(QWidget):
    territory_clicked = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(800, 640)
        self.state        = None
        self.player_name  = None
        self.selected     = None
        self.player_colors = {}
        self.hover_tid    = None
        self.setMouseTracking(True)

    def set_state(self, state, player_name, player_colors):
        self.state         = state
        self.player_name   = player_name
        self.player_colors = player_colors
        self.update()


    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        self._draw_background(painter)
        self._draw_continent_regions(painter)

        if not self.state:
            return

        self._draw_connections(painter)
        self._draw_territories(painter)
        self._draw_decorations(painter)

    def _draw_background(self, painter):

        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor("#0c1f32"))
        grad.setColorAt(0.5, QColor("#091626"))
        grad.setColorAt(1.0, QColor("#071018"))
        painter.fillRect(self.rect(), QBrush(grad))


        painter.setPen(QPen(QColor(255, 255, 255, 7), 1))
        for x in range(0, self.width(), 50):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), 50):
            painter.drawLine(0, y, self.width(), y)


        painter.setPen(QPen(QColor("#d4af37"), 2))
        painter.drawRect(4, 4, self.width() - 8, self.height() - 8)
        painter.setPen(QPen(QColor("#6b4f10"), 1))
        painter.drawRect(8, 8, self.width() - 16, self.height() - 16)

    def _draw_continent_regions(self, painter):
        for continent, pts in CONTINENT_REGIONS.items():
            r, g, b, a = CONTINENT_BG[continent]
            fill   = QColor(r, g, b, a)
            border = QColor(r, g, b, 110)
            poly   = QPolygon([QPoint(x, y) for x, y in pts])
            painter.setBrush(QBrush(fill))
            painter.setPen(QPen(border, 1.5))
            painter.drawPolygon(poly)


        for continent, (lx, ly) in CONTINENT_LABEL_POS.items():
            r, g, b, _ = CONTINENT_BG[continent]
            bonus = CONTINENT_BONUS[continent]
            text  = f"{continent}  +{bonus}"
            painter.setFont(QFont("Georgia", 8, QFont.Bold))
            painter.setPen(QColor(r, g, b).lighter(190))
            fm = QFontMetrics(painter.font())
            w  = fm.width(text)
            painter.drawText(lx - w // 2, ly, text)

    def _draw_connections(self, painter):
        drawn = set()
        pen = QPen(QColor(200, 200, 200, 45), 1.5)
        pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        for tid, tdata in TERRITORIES.items():
            for nb in tdata["neighbors"]:
                edge = tuple(sorted([tid, nb]))
                if edge not in drawn:
                    drawn.add(edge)
                    x1, y1 = TERRITORY_POSITIONS[tid]
                    x2, y2 = TERRITORY_POSITIONS[nb]
                    painter.drawLine(x1, y1, x2, y2)

    def _draw_territories(self, painter):
        for tid, (cx, cy) in TERRITORY_POSITIONS.items():
            t_data = self.state["territories"].get(tid, {})
            owner  = t_data.get("owner", "")
            troops = t_data.get("troops", 0)

            base_color  = self.player_colors.get(owner, "#4a5a6a")
            qc          = QColor(base_color)
            is_selected = (tid == self.selected)
            is_hovered  = (tid == self.hover_tid)


            if is_selected:
                for offset in (22, 16, 10):
                    alpha = int(160 * (1 - offset / 24))
                    painter.setBrush(QBrush(QColor(241, 196, 15, alpha)))
                    painter.setPen(Qt.NoPen)
                    r = HEX_R + offset
                    painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)


            poly = hex_polygon(cx, cy, HEX_R)
            grad = QRadialGradient(cx - HEX_R * 0.28, cy - HEX_R * 0.28, HEX_R * 1.6)
            grad.setColorAt(0, qc.lighter(165))
            grad.setColorAt(1, qc.darker(165))
            painter.setBrush(QBrush(grad))

            if is_selected:
                painter.setPen(QPen(QColor("#f1c40f"), 3))
            elif is_hovered:
                painter.setPen(QPen(QColor("#ffffff"), 2))
            else:
                painter.setPen(QPen(QColor("#050d14"), 1.5))

            painter.drawPolygon(poly)


            t_name = TERRITORIES[tid]["name"]
            icon   = territory_icon(t_name)
            painter.setFont(QFont("Segoe UI Symbol", 8))
            painter.setPen(QColor(255, 255, 255, 140))
            painter.drawText(QRect(cx - 20, cy - HEX_R + 5, 40, 14),
                             Qt.AlignCenter, icon)


            painter.setFont(QFont("Georgia", 7, QFont.Bold))
            painter.setPen(QColor(255, 255, 255, 210))
            painter.drawText(QRect(cx - 22, cy - 10, 44, 14), Qt.AlignCenter, tid)


            painter.setFont(QFont("Georgia", 11, QFont.Bold))
            troop_rect = QRect(cx - 18, cy + 5, 36, 18)
            painter.setPen(QColor(0, 0, 0, 200))
            painter.drawText(troop_rect.translated(1, 1), Qt.AlignCenter, str(troops))
            painter.setPen(QColor("white"))
            painter.drawText(troop_rect, Qt.AlignCenter, str(troops))

    def _draw_decorations(self, painter):

        cx, cy = self.width() - 38, self.height() - 38
        r = 20
        painter.setPen(QPen(QColor("#d4af37"), 1.5))
        painter.drawLine(cx, cy - r, cx, cy + r)
        painter.drawLine(cx - r, cy, cx + r, cy)
        painter.setPen(QPen(QColor("#d4af37"), 1))
        d = int(r * 0.65)
        painter.drawLine(cx - d, cy - d, cx + d, cy + d)
        painter.drawLine(cx + d, cy - d, cx - d, cy + d)
        painter.setFont(QFont("Georgia", 7, QFont.Bold))
        painter.setPen(QColor("#f0c040"))
        painter.drawText(cx - 4, cy - r - 3, "N")


    def mouseMoveEvent(self, event):
        prev = self.hover_tid
        self.hover_tid = None
        for tid, (x, y) in TERRITORY_POSITIONS.items():
            if math.hypot(event.x() - x, event.y() - y) <= HEX_R:
                self.hover_tid = tid
                break
        if self.hover_tid != prev:
            self.update()

    def mousePressEvent(self, event):
        for tid, (x, y) in TERRITORY_POSITIONS.items():
            if math.hypot(event.x() - x, event.y() - y) <= HEX_R:
                self.selected = tid
                self.territory_clicked.emit(tid)
                self.update()
                break



class GameWindow(QMainWindow):
    def __init__(self, network, state, player_name):
        super().__init__()
        self.network      = network
        self.state        = state
        self.player_name  = player_name
        self.signals      = GameSignals()
        self.selected_from = None
        self.selected_to   = None
        self._log_entries  = []

        players = list(state["players"].keys())
        self.player_colors = {
            players[0]: PLAYER_COLORS[0],
            players[1]: PLAYER_COLORS[1],
        }

        self.setWindowTitle("⚔ Risk: Global Dominasyon")
        self.setFixedSize(1215, 660)
        self._apply_global_style()

        self.init_ui()
        self.update_ui()

        self.signals.state_updated.connect(self.on_state_updated)
        self.signals.attack_result.connect(self.on_attack_result)
        self.signals.game_over.connect(self.on_game_over)
        self.network.on_message = self.on_message_received


    def _apply_global_style(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #07101a; }
            QWidget      { background-color: #07101a; color: #c8b89a; }
            QLabel        { background: transparent; color: #c8b89a; }
            QSpinBox {
                background-color: #0d1b2a;
                color: #f0e8d0;
                border: 1px solid #8b6914;
                border-radius: 4px;
                padding: 3px 8px;
                font-family: Georgia;
                font-size: 11px;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                background-color: #142030;
                border: 1px solid #8b6914;
            }
            QTextEdit {
                background-color: #050d14;
                color: #b8a88a;
                border: 1px solid #4a3510;
                border-radius: 4px;
                font-family: 'Courier New';
                font-size: 9px;
                padding: 4px;
            }
        """)

    def _box_style(self):
        return """
            QGroupBox {
                color: #d4af37;
                border: 1px solid #3a2800;
                border-top: 2px solid #8b6914;
                border-radius: 6px;
                margin-top: 14px;
                padding: 6px 4px 4px 4px;
                background-color: rgba(6, 12, 20, 210);
                font-family: Georgia;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                color: #d4af37;
                font-weight: bold;
                font-size: 10px;
                font-family: Georgia;
                padding: 0 5px;
            }
            QLabel { color: #c8b89a; background: transparent; }
        """

    def _btn_style(self, color):
        qc     = QColor(color)
        light  = qc.lighter(145).name()
        dark   = qc.darker(145).name()
        border = qc.lighter(175).name()
        return f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 {light}, stop:0.45 {color},
                    stop:0.55 {color}, stop:1 {dark});
                color: #f0e8d0;
                border: 1px solid {border};
                border-radius: 5px;
                padding: 5px 10px;
                font-weight: bold;
                font-family: Georgia;
                font-size: 10px;
                letter-spacing: 1px;
            }}
            QPushButton:hover {{
                background: {light};
                border: 1px solid #f0c040;
                color: white;
            }}
            QPushButton:pressed {{
                background: {dark};
            }}
            QPushButton:disabled {{
                background: #111820;
                color: #3a3a3a;
                border: 1px solid #1e2830;
            }}
        """


    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout()
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(8, 8, 8, 8)
        central.setLayout(main_layout)


        self.map_widget = MapWidget()
        self.map_widget.territory_clicked.connect(self.on_territory_clicked)
        main_layout.addWidget(self.map_widget)


        side = QWidget()
        side.setStyleSheet("QWidget { background-color: #091420; }")
        side_layout = QVBoxLayout()
        side_layout.setSpacing(6)
        side_layout.setContentsMargins(5, 5, 5, 5)
        side_layout.addStretch(0)
        side.setLayout(side_layout)

        scroll = QScrollArea()
        scroll.setFixedWidth(390)
        scroll.setWidgetResizable(True)
        scroll.setWidget(side)
        scroll.setStyleSheet("QScrollArea { border: none; background-color: #091420; }"
                             "QScrollBar:vertical { width: 6px; background: #091420; }"
                             "QScrollBar::handle:vertical { background: #3a2800; border-radius: 3px; }")
        main_layout.addWidget(scroll)


        self.info_box = QGroupBox("⚔  OYUN BİLGİSİ")
        self.info_box.setStyleSheet(self._box_style())
        info_lay = QVBoxLayout()
        info_lay.setSpacing(4)
        self.info_box.setLayout(info_lay)

        self.turn_label = QLabel("")
        self.turn_label.setFont(QFont("Georgia", 12, QFont.Bold))
        self.turn_label.setWordWrap(True)
        info_lay.addWidget(self.turn_label)

        self.phase_label = QLabel("")
        self.phase_label.setFont(QFont("Georgia", 10))
        info_lay.addWidget(self.phase_label)

        self.troops_label = QLabel("")
        self.troops_label.setFont(QFont("Georgia", 10))
        info_lay.addWidget(self.troops_label)


        pill_row = QHBoxLayout()
        pill_row.setSpacing(8)
        players = list(self.state["players"].keys())
        for i, pname in enumerate(players):
            col  = PLAYER_COLORS[i]
            pill = QLabel(f"  {pname}  ")
            pill.setFont(QFont("Georgia", 8, QFont.Bold))
            pill.setStyleSheet(f"""
                background-color: {col};
                color: white;
                border-radius: 8px;
                padding: 2px 6px;
            """)
            pill_row.addWidget(pill)
        pill_row.addStretch()
        info_lay.addLayout(pill_row)

        side_layout.addWidget(self.info_box)

        self.select_box = QGroupBox("🎯  SEÇİM")
        self.select_box.setStyleSheet(self._box_style())
        sel_lay = QVBoxLayout()
        sel_lay.setSpacing(3)
        self.select_box.setLayout(sel_lay)

        self.from_label = QLabel("Kaynak:  —")
        self.from_label.setFont(QFont("Georgia", 10))
        sel_lay.addWidget(self.from_label)

        self.to_label = QLabel("Hedef:   —")
        self.to_label.setFont(QFont("Georgia", 10))
        sel_lay.addWidget(self.to_label)

        side_layout.addWidget(self.select_box)

        action_box = QGroupBox("🛡  TAKVİYE / HAREKET")
        action_box.setStyleSheet(self._box_style())
        act_lay = QVBoxLayout()
        act_lay.setSpacing(5)
        action_box.setLayout(act_lay)

        spin_row = QHBoxLayout()
        troops_lbl = QLabel("Asker:")
        troops_lbl.setFont(QFont("Georgia", 9))
        spin_row.addWidget(troops_lbl)
        self.troops_spin = QSpinBox()
        self.troops_spin.setMinimum(1)
        self.troops_spin.setMaximum(99)
        self.troops_spin.setFixedHeight(30)
        self.troops_spin.setFixedWidth(70)
        spin_row.addWidget(self.troops_spin)
        spin_row.addStretch()
        act_lay.addLayout(spin_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.reinforce_btn = QPushButton("⚑  Takviye Et")
        self.reinforce_btn.setStyleSheet(self._btn_style("#1a6e38"))
        self.reinforce_btn.setFixedHeight(30)
        self.reinforce_btn.clicked.connect(self.do_reinforce)
        btn_row.addWidget(self.reinforce_btn)

        self.fortify_btn = QPushButton("🚶  Taşı")
        self.fortify_btn.setStyleSheet(self._btn_style("#1a4a7a"))
        self.fortify_btn.setFixedHeight(30)
        self.fortify_btn.clicked.connect(self.do_fortify)
        btn_row.addWidget(self.fortify_btn)
        act_lay.addLayout(btn_row)

        side_layout.addWidget(action_box)

        self.attack_box = QGroupBox("⚔  SALDIRI")
        self.attack_box.setStyleSheet(self._box_style())
        self.attack_box.setFixedHeight(210)
        atk_lay = QVBoxLayout()
        atk_lay.setSpacing(6)
        atk_lay.setContentsMargins(6, 6, 6, 6)
        self.attack_box.setLayout(atk_lay)

        dice_row = QHBoxLayout()
        dice_lbl = QLabel("Zar (1-3):")
        dice_lbl.setFont(QFont("Georgia", 9))
        dice_row.addWidget(dice_lbl)
        self.dice_spin = QSpinBox()
        self.dice_spin.setMinimum(1)
        self.dice_spin.setMaximum(3)
        self.dice_spin.setValue(1)
        self.dice_spin.setFixedHeight(30)
        self.dice_spin.setFixedWidth(60)
        dice_row.addWidget(self.dice_spin)
        self.attack_btn = QPushButton("⚔  Saldır!")
        self.attack_btn.setStyleSheet(self._btn_style("#7a1515"))
        self.attack_btn.setFixedHeight(30)
        self.attack_btn.clicked.connect(self.do_attack)
        dice_row.addWidget(self.attack_btn)
        atk_lay.addLayout(dice_row)

        for prefix, attr in [("Sal:", "atk_dice"), ("Sav:", "def_dice")]:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            lbl = QLabel(prefix)
            lbl.setFont(QFont("Georgia", 8))
            lbl.setFixedWidth(32)
            row.addWidget(lbl)
            widget = DiceWidget()
            setattr(self, f"{attr}_widget", widget)
            row.addWidget(widget)
            atk_lay.addLayout(row)

        side_layout.addWidget(self.attack_box)

        self.end_turn_btn = QPushButton("🚩  TURU BİTİR")
        self.end_turn_btn.setFont(QFont("Georgia", 11, QFont.Bold))
        self.end_turn_btn.setFixedHeight(46)
        self.end_turn_btn.setStyleSheet(self._btn_style("#3d1270"))
        self.end_turn_btn.clicked.connect(self.do_end_turn)
        side_layout.addWidget(self.end_turn_btn)

        self.log_box = QGroupBox("📜  SAVAŞ KAYITLARI")
        self.log_box.setStyleSheet(self._box_style())
        log_lay = QVBoxLayout()
        log_lay.setContentsMargins(4, 4, 4, 4)
        self.log_box.setLayout(log_lay)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        log_lay.addWidget(self.log_text)

        side_layout.addWidget(self.log_box)

    def on_territory_clicked(self, tid):
        if not self.is_my_turn():
            return

        phase  = self.state["phase"]
        t_data = self.state["territories"][tid]

        def territory_label(t):
            name = TERRITORIES[t]["name"]
            return f"{territory_icon(name)} {t} — {name}"

        if phase == "reinforcement":
            if t_data["owner"] == self.player_name:
                self.selected_from = tid
                self.from_label.setText(f"Kaynak:  {territory_label(tid)}")

        elif phase == "attack":
            if t_data["owner"] == self.player_name:
                self.selected_from = tid
                self.from_label.setText(f"Kaynak:  {territory_label(tid)}")
                self.selected_to = None
                self.to_label.setText("Hedef:   —")
            elif self.selected_from and t_data["owner"] != self.player_name:
                if tid in TERRITORIES[self.selected_from]["neighbors"]:
                    self.selected_to = tid
                    self.to_label.setText(f"Hedef:   {territory_label(tid)}")

        elif phase == "fortify":
            if t_data["owner"] == self.player_name:
                if not self.selected_from or tid == self.selected_from:
                    self.selected_from = tid
                    self.selected_to = None
                    self.from_label.setText(f"Kaynak:  {territory_label(tid)}")
                    self.to_label.setText("Hedef:   —")
                else:
                    self.selected_to = tid
                    self.to_label.setText(f"Hedef:   {territory_label(tid)}")

    def do_reinforce(self):
        if not self.selected_from:
            QMessageBox.warning(self, "Hata", "Bir bölge seçin!")
            return
        troops    = self.troops_spin.value()
        available = self.state["players"][self.player_name]["troops_to_place"]
        if troops > available:
            QMessageBox.warning(self, "Hata", f"Sadece {available} askeriniz var!")
            return
        self.network.reinforce(self.selected_from, troops)

    def do_attack(self):
        if not self.selected_from or not self.selected_to:
            QMessageBox.warning(self, "Hata", "Kaynak ve hedef seçin!")
            return
        if self.state["territories"][self.selected_from]["troops"] <= 1:
            QMessageBox.warning(self, "Hata", "Saldırmak için en az 2 asker gerekli!")
            return
        self.network.attack(self.selected_from, self.selected_to, self.dice_spin.value())

    def do_fortify(self):
        if not self.selected_from or not self.selected_to:
            QMessageBox.warning(self, "Hata", "Kaynak ve hedef seçin!")
            return
        if self.selected_from == self.selected_to:
            QMessageBox.warning(self, "Hata", "Farklı bir hedef seçin!")
            return
        troops = self.troops_spin.value()
        available = self.state["territories"][self.selected_from]["troops"] - 1
        if available < 1:
            QMessageBox.warning(self, "Hata", "Bu bölgede taşınacak asker yok!")
            return
        if troops > available:
            QMessageBox.warning(self, "Hata", f"En fazla {available} asker taşıyabilirsiniz!")
            return
        self.network.fortify(self.selected_from, self.selected_to, troops)

    def do_end_turn(self):
        self.network.end_turn()
        self._reset_selection()

    def _reset_selection(self):
        self.selected_from = None
        self.selected_to   = None
        self.from_label.setText("Kaynak:  —")
        self.to_label.setText("Hedef:   —")

    def is_my_turn(self):
        return self.state["current_turn"] == self.player_name

    def update_ui(self):
        self.map_widget.set_state(self.state, self.player_name, self.player_colors)

        is_my_turn = self.is_my_turn()
        phase      = self.state["phase"]
        current    = self.state["current_turn"]
        troops     = self.state["players"].get(self.player_name, {}).get("troops_to_place", 0)

        if is_my_turn:
            self.turn_label.setText("🟢  SIRANIZ!")
            self.turn_label.setStyleSheet("color: #2ecc71; background: transparent;")
        else:
            self.turn_label.setText(f"🔴  Sıra: {current}")
            self.turn_label.setStyleSheet("color: #e74c3c; background: transparent;")

        phase_map = {
            "reinforcement": "🛡  Takviye Aşaması",
            "attack":        "⚔  Saldırı Aşaması",
            "fortify":       "🚶  Hareket Aşaması",
        }
        self.phase_label.setText(phase_map.get(phase, phase))
        self.troops_label.setText(f"Yerleştirilecek Asker: {troops}")

        self.reinforce_btn.setEnabled(is_my_turn and phase == "reinforcement")
        self.attack_btn.setEnabled(is_my_turn and phase == "attack")
        self.fortify_btn.setEnabled(is_my_turn and phase == "fortify")
        self.end_turn_btn.setEnabled(is_my_turn)

    def on_message_received(self, msg):
        if msg["type"] == "state":
            self.signals.state_updated.emit(msg["state"])
        elif msg["type"] == "attack_result":
            self.signals.attack_result.emit(msg)
        elif msg["type"] == "error":
            QMessageBox.warning(self, "Hata", msg["message"])

    def on_state_updated(self, state):
        self.state = state
        self.update_ui()
        if state.get("winner"):
            self.on_game_over(state["winner"])

    def on_attack_result(self, result):
        atk_rolls = result["attacker_rolls"]
        def_rolls = result["defender_rolls"]
        atk_loss  = result["attacker_loss"]
        def_loss  = result["defender_loss"]
        from_t    = result["from"]
        to_t      = result["to"]

        self.atk_dice_widget.set_rolls(atk_rolls, "#c0392b")
        self.def_dice_widget.set_rolls(def_rolls, "#2980b9")

        conquered = result.get("conquered", False)
        entry = (
            f"<div style='margin:2px 0;'>"
            f"<span style='color:#d4af37;'>"
            f"⚔ <b>{from_t}</b> → <b>{to_t}</b></span><br>"
            f"<span style='color:#e74c3c;'>Sal: {atk_rolls} "
            f"<span style='color:#ff7675;'>(-{atk_loss})</span></span> &nbsp;"
            f"<span style='color:#3498db;'>Sav: {def_rolls} "
            f"<span style='color:#74b9ff;'>(-{def_loss})</span></span>"
        )
        if conquered:
            entry += f"<br><span style='color:#f1c40f;'>✅ <b>{to_t} fethedildi!</b></span>"
            self.selected_to = None
            self.to_label.setText("Hedef:   —")
        entry += "</div><hr style='border:0;border-top:1px solid #142030;margin:1px 0;'>"

        self._log_entries = self._log_entries[-18:]
        self._log_entries.append(entry)
        self.log_text.setHtml("".join(self._log_entries))
        sb = self.log_text.verticalScrollBar()
        sb.setValue(sb.maximum())

    def on_game_over(self, winner):
        if winner == self.player_name:
            msg = "🏆  Tebrikler! Savaşı kazandınız!"
        else:
            msg = f"💀  {winner} savaşı kazandı!"

        reply = QMessageBox.question(
            self, "Oyun Bitti!",
            msg + "\n\nTekrar oynamak ister misiniz?",
            QMessageBox.Yes | QMessageBox.No,
        )
        self.network.disconnect()
        if reply == QMessageBox.Yes:
            from client.main import LoginWindow
            self.login_window = LoginWindow()
            self.login_window.show()
        self.close()
