"""
ui/main_window.py
Interface Pépito style Siri :
- Orbe seule, flottante, transparente, coin bas-droite
- Clic droit  → barre de saisie texte
- Double-clic → active le micro
- "Pépito dis-moi !"  → mode écoute active (orbe verte)
- "Pépito attends"    → retour idle (orbe bleue)
- Bulle de texte flottante à gauche de l'orbe (fade in/out)
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit,
    QSystemTrayIcon, QMenu, QApplication, QGraphicsOpacityEffect
)
from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve, QPoint, Signal
)
from PySide6.QtGui import (
    QColor, QIcon, QPixmap, QPainter, QBrush, QAction
)

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.assistant import AssistantCore
from ui.widgets import OrbWidget
from ui.styles import MAIN_STYLESHEET, BUBBLE_STYLESHEET
from utils.logger import get_logger

logger = get_logger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
class SpeechBubble(QWidget):
    """Bulle de réponse flottante — fade in / fade out automatique."""

    def __init__(self):
        super().__init__(None)          # Pas de parent → fenêtre indépendante
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.label = QLabel("")
        self.label.setObjectName("bubbleLabel")
        self.label.setWordWrap(True)
        self.label.setMaximumWidth(320)
        self.label.setMinimumWidth(120)
        self.label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.label)

        self.setStyleSheet(BUBBLE_STYLESHEET)

        # Opacité
        self._fx = QGraphicsOpacityEffect(self)
        self._fx.setOpacity(0.0)
        self.setGraphicsEffect(self._fx)

        self._anim_in = QPropertyAnimation(self._fx, b"opacity")
        self._anim_in.setDuration(250)
        self._anim_in.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._anim_out = QPropertyAnimation(self._fx, b"opacity")
        self._anim_out.setDuration(400)
        self._anim_out.setEasingCurve(QEasingCurve.Type.InCubic)
        self._anim_out.finished.connect(self.hide)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)

    def show_text(self, text: str, duration_ms: int = 4000):
        if len(text) > 220:
            text = text[:217] + "…"
        self.label.setText(text)
        self.adjustSize()
        self.show()
        self.raise_()

        self._anim_out.stop()
        self._anim_in.setStartValue(float(self._fx.opacity()))
        self._anim_in.setEndValue(1.0)
        self._anim_in.start()

        self._timer.stop()
        self._timer.start(duration_ms)

    def _fade_out(self):
        self._anim_in.stop()
        self._anim_out.setStartValue(1.0)
        self._anim_out.setEndValue(0.0)
        self._anim_out.start()


# ─────────────────────────────────────────────────────────────────────────────
class InputBar(QWidget):
    """Barre de saisie discrète — apparaît sur clic droit, disparaît après envoi."""

    submitted = Signal(str)

    def __init__(self):
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)

        self.field = QLineEdit()
        self.field.setObjectName("inputBar")
        self.field.setPlaceholderText("Tapez une commande…")
        self.field.returnPressed.connect(self._send)

        self.btn = QPushButton("➤")
        self.btn.setObjectName("inputBarBtn")
        self.btn.setFixedSize(36, 36)
        self.btn.clicked.connect(self._send)

        layout.addWidget(self.field)
        layout.addWidget(self.btn)

        self.setFixedSize(300, 54)
        self.setStyleSheet(BUBBLE_STYLESHEET)
        self.hide()

    def _send(self):
        text = self.field.text().strip()
        if text:
            self.field.clear()
            self.hide()
            self.submitted.emit(text)

    def toggle(self, global_pos: QPoint):
        if self.isVisible():
            self.hide()
        else:
            self.move(global_pos.x() - self.width() // 2,
                      global_pos.y() + 80)
            self.show()
            self.raise_()
            self.field.setFocus()


# ─────────────────────────────────────────────────────────────────────────────
class AssistantWindow(QMainWindow):
    """
    Fenêtre principale de Pépito.
    Orbe flottante 140×140, coin bas-droit, toujours au-dessus.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pépito")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(140, 140)

        self._drag_pos = None
        self._active   = False      # Mode écoute continue actif ?

        # ── Core assistant ────────────────────────────────────────
        self.assistant = AssistantCore()
        self.assistant.response_ready.connect(self._on_response)
        self.assistant.status_changed.connect(self._on_status)
        self.assistant.listening_started.connect(self._on_listen_start)
        self.assistant.listening_stopped.connect(self._on_listen_stop)
        self.assistant.wake_detected.connect(lambda: self.set_active(True))
        self.assistant.sleep_detected.connect(lambda: self.set_active(False))

        # ── UI ────────────────────────────────────────────────────
        self._build_ui()
        self._build_tray()
        self.setStyleSheet(MAIN_STYLESHEET)

        # ── Widgets flottants (fenêtres indépendantes) ────────────
        self.bubble    = SpeechBubble()
        self.input_bar = InputBar()
        self.input_bar.submitted.connect(self._on_text_input)

        # ── Position initiale + bienvenue ─────────────────────────
        self._position_to_corner()
        QTimer.singleShot(600, self._welcome)

    # ── Construction UI ──────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 8)
        layout.setSpacing(4)

        self.orb = OrbWidget()
        self.orb.setFixedSize(100, 100)
        self.orb.setCursor(Qt.CursorShape.PointingHandCursor)
        self.orb.setToolTip("Clic droit : taper\nDouble-clic : micro")
        layout.addWidget(self.orb, alignment=Qt.AlignmentFlag.AlignCenter)

        self.status_dot = QLabel("●")
        self.status_dot.setObjectName("statusDot")
        self.status_dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_dot.setFixedHeight(12)
        layout.addWidget(self.status_dot)

    def _build_tray(self):
        px = QPixmap(32, 32)
        px.fill(Qt.GlobalColor.transparent)
        p = QPainter(px)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QBrush(QColor("#00d4ff")))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(4, 4, 24, 24)
        p.end()

        self.tray = QSystemTrayIcon(QIcon(px), self)
        self.tray.setToolTip("Pépito — Assistant IA")

        menu = QMenu()
        menu.addAction(QAction("Afficher",     self, triggered=self.show))
        menu.addAction(QAction("Saisie texte", self, triggered=self._open_input))
        menu.addSeparator()
        menu.addAction(QAction("Quitter",      self, triggered=self._quit))
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    # ── Positionnement ───────────────────────────────────────────
    def _position_to_corner(self):
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.right()  - self.width()  - 20,
                  screen.bottom() - self.height() - 60)

    # ── Événements assistant ─────────────────────────────────────
    def _welcome(self):
        self._show_bubble(
            "Bonjour ! Clic droit pour taper.\n"
            "Double-clic pour le micro.\n"
            "Dites « Pépito dis-moi ! » pour m'activer.",
            duration=5000
        )
        self.orb.set_state("idle")

    def _on_text_input(self, text: str):
        self._show_bubble(f"» {text}", duration=2000)
        self.orb.set_state("thinking")
        self.assistant.process_command(text)

    def _on_response(self, text: str):
        self._show_bubble(text, duration=5000)
        self.orb.set_state("listening" if self._active else "idle")

    def _on_status(self, status: str):
        self.status_dot.setToolTip(status)

    def _on_listen_start(self):
        self.orb.set_state("listening")
        self._show_bubble("J'écoute…", duration=10000)

    def _on_listen_stop(self):
        if not self._active:
            self.orb.set_state("idle")

    # ── Bulle flottante ──────────────────────────────────────────
    def _show_bubble(self, text: str, duration: int = 4000):
        orb_global = self.mapToGlobal(QPoint(0, 0))
        screen     = QApplication.primaryScreen().availableGeometry()

        # Positionner à gauche de l'orbe
        bx = orb_global.x() - 340 - 14
        by = orb_global.y() + self.height() // 2 - 35

        # Si trop à gauche de l'écran → se mettre à droite
        if bx < screen.left() + 8:
            bx = orb_global.x() + self.width() + 14

        # Garder dans l'écran verticalement
        by = max(screen.top() + 8, min(by, screen.bottom() - 100))

        self.bubble.move(bx, by)
        self.bubble.show_text(text, duration)

    # ── Saisie texte ─────────────────────────────────────────────
    def _open_input(self):
        center = self.mapToGlobal(QPoint(self.width() // 2, self.height() // 2))
        self.input_bar.toggle(center)

    # ── Wake / Sleep ─────────────────────────────────────────────
    def set_active(self, active: bool):
        self._active = active
        if active:
            self.orb.set_state("listening")
            self._show_bubble("Je vous écoute, parlez !", duration=3000)
            self.assistant.start_listening()
        else:
            self.orb.set_state("idle")
            self._show_bubble("Je me mets en pause.", duration=2000)
            self.assistant.stop_listening()

    # ── Drag (clic gauche) ───────────────────────────────────────
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
        elif e.button() == Qt.MouseButton.RightButton:
            self._open_input()

    def mouseMoveEvent(self, e):
        if self._drag_pos and e.buttons() == Qt.MouseButton.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag_pos)
            if self.bubble.isVisible():
                self._show_bubble(self.bubble.label.text())

    def mouseReleaseEvent(self, e):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.assistant.start_listening()

    # ── Tray ─────────────────────────────────────────────────────
    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isHidden():
                self.show()
                self.raise_()

    def _quit(self):
        self.assistant.shutdown()
        QApplication.quit()

    def closeEvent(self, e):
        """Croix = réduire dans le tray, pas quitter."""
        e.ignore()
        self.hide()
        self.tray.showMessage(
            "Pépito",
            "Réduit dans la barre système. Cliquez sur l'icône pour rouvrir.",
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )
