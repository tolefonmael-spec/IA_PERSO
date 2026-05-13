"""
utils/custom_commands.py
Chargeur de commandes personnalisées depuis custom_commands.json.
Permet d'étendre JARVIS sans toucher au code source.
"""

import json
import os
import re
import subprocess
import webbrowser
from typing import Dict, Any, List
from utils.logger import get_logger

logger = get_logger(__name__)

CUSTOM_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "custom_commands.json"
)


class CustomCommandLoader:
    """
    Charge et enregistre les commandes personnalisées.
    S'intègre avec ActionExecutor via la méthode register().
    """

    def __init__(self):
        self.commands: List[Dict] = []
        self._load()

    def _load(self):
        """Charge les commandes depuis le fichier JSON"""
        if not os.path.exists(CUSTOM_FILE):
            logger.info("Pas de fichier custom_commands.json.")
            return
        try:
            with open(CUSTOM_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.commands = data.get("commands", [])
            logger.info(f"{len(self.commands)} commandes personnalisées chargées.")
        except Exception as e:
            logger.error(f"Erreur chargement custom_commands.json : {e}")

    def match(self, text: str) -> Dict[str, Any]:
        """
        Vérifie si le texte correspond à une commande custom.
        Retourne un intent formaté ou None.
        """
        text_lower = text.lower().strip()
        for cmd in self.commands:
            trigger = cmd.get("trigger", "")
            if re.search(trigger, text_lower, re.IGNORECASE):
                return {
                    "type": f"custom_{cmd.get('action', 'respond')}",
                    "entities": cmd.get("params", {}),
                    "raw": text,
                    "confidence": 0.95,
                    "_custom_cmd": cmd
                }
        return None

    def execute_custom(self, intent: Dict) -> str:
        """Exécute une commande personnalisée"""
        cmd = intent.get("_custom_cmd", {})
        action = cmd.get("action", "respond")
        params = cmd.get("params", {})
        desc = cmd.get("description", "Commande exécutée.")

        try:
            if action == "open_app":
                name = params.get("name", "")
                subprocess.Popen([name], shell=True)
                return f"✅ {desc}"

            elif action == "open_url":
                url = params.get("url", "")
                webbrowser.open(url)
                return f"🌐 {desc}"

            elif action == "open_folder":
                path = params.get("path", "")
                from pathlib import Path
                import platform
                p = Path(path)
                if p.exists():
                    if platform.system() == "Windows":
                        subprocess.Popen(["explorer.exe", str(p)])
                    else:
                        subprocess.Popen(["xdg-open", str(p)])
                    return f"📁 {desc}"
                else:
                    return f"❌ Dossier introuvable : {path}"

            elif action == "run_command":
                command = params.get("command", "")
                subprocess.Popen(command, shell=True)
                return f"⚙️ {desc}"

            elif action == "respond":
                return params.get("text", desc)

            else:
                return f"Action inconnue : {action}"

        except Exception as e:
            logger.error(f"Erreur commande custom : {e}")
            return f"Erreur : {e}"
