"""
core/history.py
Gestion de l'historique des commandes JARVIS.
Sauvegarde dans un fichier JSON local.
"""

import json
import os
from datetime import datetime
from typing import List, Dict
from utils.logger import get_logger

logger = get_logger(__name__)

HISTORY_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "logs", "history.json"
)


class CommandHistory:
    """Gère la persistance de l'historique des commandes"""

    def __init__(self, max_entries: int = 500):
        self.max_entries = max_entries
        self._ensure_file()

    def _ensure_file(self):
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        if not os.path.exists(HISTORY_FILE):
            self._write([])

    def save(self, command: str, response: str = ""):
        """Sauvegarde une commande dans l'historique"""
        try:
            entries = self._read()
            entries.append({
                "timestamp": datetime.now().isoformat(),
                "command": command,
                "response": response
            })
            # Limiter la taille
            if len(entries) > self.max_entries:
                entries = entries[-self.max_entries:]
            self._write(entries)
        except Exception as e:
            logger.warning(f"Impossible de sauvegarder l'historique : {e}")

    def get_recent(self, n: int = 20) -> List[Dict]:
        """Retourne les n dernières commandes"""
        try:
            entries = self._read()
            return entries[-n:][::-1]  # Plus récent en premier
        except Exception:
            return []

    def get_all(self) -> List[Dict]:
        """Retourne tout l'historique"""
        try:
            return self._read()
        except Exception:
            return []

    def clear(self):
        """Efface l'historique"""
        self._write([])

    def _read(self) -> List[Dict]:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, entries: List[Dict]):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
