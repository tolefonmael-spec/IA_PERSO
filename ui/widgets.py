"""
ui/widgets.py
OrbWidget animée — 4 états : idle, listening, thinking, responding
"""
import math
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QPainter, QColor, QBrush, QPen, QRadialGradient


class OrbWidget(QWidget):
    """
    Orbe animée style Siri.
    idle       → sphère bleue pulsation lente
    listening  → ondes vertes sortantes
    thinking   → rotation d'arcs oranges
    responding → pulsation violette rapide
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(80, 80)
        self._state = "idle"
        self._frame = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(25)  # 40 fps

    def set_state(self, state: str):
        self._state = state
        self._frame = 0

    def _tick(self):
        self._frame += 1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        r = min(w, h) * 0.38
        t = self._frame * 0.05

        {
            "idle":       self._idle,
            "listening":  self._listening,
            "thinking":   self._thinking,
            "responding": self._responding,
        }.get(self._state, self._idle)(p, cx, cy, r, t)

    # ── Idle : sphère bleue, pulsation douce ──────────────────────
    def _idle(self, p, cx, cy, r, t):
        pulse = math.sin(t * 0.8) * 0.06
        R = r * (1 + pulse)

        # Halo externe doux
        for i in range(4):
            hr = R + (i + 1) * 5
            alpha = max(0, 35 - i * 8)
            g = QRadialGradient(cx, cy, hr)
            g.setColorAt(0, QColor(0, 200, 255, alpha))
            g.setColorAt(1, QColor(0, 200, 255, 0))
            p.setBrush(QBrush(g)); p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(cx, cy), hr, hr)

        # Corps
        g = QRadialGradient(cx - R * 0.28, cy - R * 0.28, R * 1.3)
        g.setColorAt(0,   QColor(90, 220, 255))
        g.setColorAt(0.5, QColor(0, 140, 215))
        g.setColorAt(1,   QColor(0, 50, 110))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(0, 190, 255, 100), 1.2))
        p.drawEllipse(QPointF(cx, cy), R, R)

        # Reflet
        g2 = QRadialGradient(cx - R * 0.2, cy - R * 0.3, R * 0.45)
        g2.setColorAt(0, QColor(255, 255, 255, 160))
        g2.setColorAt(1, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(g2)); p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx - R * 0.12, cy - R * 0.15), R * 0.32, R * 0.22)

    # ── Listening : ondes vertes sortantes ───────────────────────
    def _listening(self, p, cx, cy, r, t):
        # Ondes
        for i in range(5):
            phase = (t * 1.4 + i * 1.3) % (math.pi * 2)
            frac  = phase / (math.pi * 2)
            wr    = r * (1.05 + frac * 1.0)
            alpha = int(160 * (1.0 - frac))
            p.setPen(QPen(QColor(0, 255, 140, alpha), 2.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(cx, cy), wr, wr)

        # Corps vert
        pulse = math.sin(t * 3.5) * 0.09
        R = r * (1 + pulse)
        g = QRadialGradient(cx - R * 0.25, cy - R * 0.25, R * 1.2)
        g.setColorAt(0,   QColor(80, 255, 160))
        g.setColorAt(0.5, QColor(0, 190, 90))
        g.setColorAt(1,   QColor(0, 70, 35))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(0, 255, 130, 140), 1.5))
        p.drawEllipse(QPointF(cx, cy), R, R)

        # Reflet
        g2 = QRadialGradient(cx - R * 0.2, cy - R * 0.3, R * 0.4)
        g2.setColorAt(0, QColor(255, 255, 255, 140))
        g2.setColorAt(1, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(g2)); p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx - R*0.1, cy - R*0.15), R*0.28, R*0.18)

    # ── Thinking : arcs rotatifs oranges ─────────────────────────
    def _thinking(self, p, cx, cy, r, t):
        from PySide6.QtCore import QRectF
        pulse = math.sin(t * 2.5) * 0.04
        R = r * (1 + pulse)

        # Corps orange
        g = QRadialGradient(cx, cy, R)
        g.setColorAt(0,   QColor(255, 170, 40))
        g.setColorAt(0.6, QColor(200, 90, 0))
        g.setColorAt(1,   QColor(70, 30, 0))
        p.setBrush(QBrush(g)); p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), R, R)

        # Arcs rotatifs
        rect = QRectF(cx - R * 1.35, cy - R * 1.35, R * 2.7, R * 2.7)
        for i in range(3):
            angle = int((t * 220 + i * 120) % 360)
            span  = 55 + i * 18
            pen = QPen(QColor(255, 195, 40, 200 - i * 55), 2.5 - i * 0.5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(rect, angle * 16, span * 16)

    # ── Responding : pulsation violette ─────────────────────────
    def _responding(self, p, cx, cy, r, t):
        pulse = math.sin(t * 5) * 0.13
        R = r * (1 + pulse)

        # Halo violet
        hg = QRadialGradient(cx, cy, R * 1.6)
        hg.setColorAt(0, QColor(150, 40, 255, 70))
        hg.setColorAt(1, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(hg)); p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), R * 1.6, R * 1.6)

        # Corps
        g = QRadialGradient(cx - R*0.28, cy - R*0.28, R*1.2)
        g.setColorAt(0,   QColor(200, 90, 255))
        g.setColorAt(0.5, QColor(120, 25, 200))
        g.setColorAt(1,   QColor(40, 0, 80))
        p.setBrush(QBrush(g))
        p.setPen(QPen(QColor(170, 70, 255, 140), 1.5))
        p.drawEllipse(QPointF(cx, cy), R, R)

        # Reflet
        g2 = QRadialGradient(cx - R*0.2, cy - R*0.3, R*0.4)
        g2.setColorAt(0, QColor(255, 255, 255, 130))
        g2.setColorAt(1, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(g2)); p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx - R*0.1, cy - R*0.15), R*0.28, R*0.18)
