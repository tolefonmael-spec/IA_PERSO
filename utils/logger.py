"""
utils/logger.py
Configuration du système de logging JARVIS.
Logs dans la console + fichier rotatif.
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional

_configured = False
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")


def setup_logger(level: int = logging.INFO) -> logging.Logger:
    """
    Configure le logger racine JARVIS.
    À appeler une seule fois au démarrage (main.py).
    """
    global _configured
    if _configured:
        return logging.getLogger("jarvis")

    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger("jarvis")
    logger.setLevel(level)

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
        datefmt="%H:%M:%S"
    )

    # ── Console handler ──────────────────────────────────────
    console = logging.StreamHandler()
    console.setLevel(level)
    console.setFormatter(fmt)
    logger.addHandler(console)

    # ── Fichier rotatif (5 MB max, 3 backups) ────────────────
    log_file = os.path.join(LOG_DIR, "jarvis.log")
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8"
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    _configured = True
    logger.info("Logger JARVIS configuré.")
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Retourne un sous-logger nommé.
    Usage : logger = get_logger(__name__)
    """
    # S'assurer que le root logger est configuré
    if not _configured:
        setup_logger()
    # Sous-logger qui hérite de la config racine
    return logging.getLogger(f"jarvis.{name}")
