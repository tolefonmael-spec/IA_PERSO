"""
Pepito - Assistant IA Windows
Point d'entree principal
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from ui.main_window import AssistantWindow
from utils.logger import setup_logger


def main():
    setup_logger()

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Pepito")
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)

    window = AssistantWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
