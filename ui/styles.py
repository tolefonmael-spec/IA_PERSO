"""
ui/styles.py — Thème Pépito, style Siri moderne
"""

MAIN_STYLESHEET = """
QMainWindow {
    background: transparent;
}

#central {
    background: transparent;
}
"""

BUBBLE_STYLESHEET = """
/* Bulle de réponse flottante */
#bubbleLabel {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(10, 18, 35, 230),
        stop:1 rgba(5, 10, 22, 240)
    );
    border: 1px solid rgba(0, 210, 255, 70);
    border-radius: 14px;
    color: #d8efff;
    font-size: 13px;
    font-family: 'Segoe UI', sans-serif;
    padding: 10px 14px;
}

/* Barre de saisie */
#inputBar {
    background: rgba(8, 15, 30, 220);
    border: 1px solid rgba(0, 210, 255, 80);
    border-radius: 18px;
    color: #e0f4ff;
    font-size: 13px;
    font-family: 'Segoe UI', sans-serif;
    padding: 6px 14px;
    selection-background-color: rgba(0, 150, 255, 100);
}
#inputBar:focus {
    border: 1px solid rgba(0, 210, 255, 180);
}

#inputBarBtn {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 #0090d0, stop:1 #005090);
    border: none;
    border-radius: 18px;
    color: white;
    font-size: 15px;
}
#inputBarBtn:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 #00c0ff, stop:1 #0070c0);
}

/* Dot de status */
#statusDot {
    color: rgba(0, 210, 255, 100);
    font-size: 8px;
}

/* Tooltips */
QToolTip {
    background: rgba(5, 12, 25, 220);
    color: #00d4ff;
    border: 1px solid rgba(0, 210, 255, 60);
    border-radius: 6px;
    font-size: 11px;
    padding: 4px 8px;
}
"""
