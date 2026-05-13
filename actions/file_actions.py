"""
actions/file_actions.py
Ouverture de fichiers et dossiers, création de mémos.
"""

import os
import subprocess
import platform
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
from utils.logger import get_logger

logger = get_logger(__name__)

# Dossiers spéciaux Windows
SPECIAL_FOLDERS = {
    "Documents": Path.home() / "Documents",
    "Desktop": Path.home() / "Desktop",
    "Downloads": Path.home() / "Downloads",
    "Pictures": Path.home() / "Pictures",
    "Music": Path.home() / "Music",
    "Videos": Path.home() / "Videos",
}


class FileActions:
    """Gère l'ouverture de fichiers et dossiers"""

    def open_folder(self, entities: Dict, raw: str) -> str:
        """Ouvre un dossier dans l'explorateur"""
        path_str = entities.get("path") or entities.get("value", "")

        # Résolution des dossiers spéciaux
        resolved = self._resolve_path(path_str)

        if resolved and resolved.exists():
            logger.info(f"Ouverture dossier : {resolved}")
            self._open_in_explorer(str(resolved))
            return f"📁 Dossier ouvert : {resolved.name}"
        elif resolved:
            return f"❌ Dossier introuvable : {resolved}"
        else:
            return f"❌ Je ne trouve pas le dossier '{path_str}'."

    def open_file(self, entities: Dict, raw: str) -> str:
        """Ouvre un fichier avec l'application associée"""
        path_str = entities.get("path", "").strip()

        if not path_str:
            return "Quel fichier voulez-vous ouvrir ?"

        resolved = self._resolve_path(path_str)

        if resolved and resolved.exists():
            logger.info(f"Ouverture fichier : {resolved}")
            self._open_with_default(str(resolved))
            return f"📄 Fichier ouvert : {resolved.name}"

        # Chercher dans les dossiers courants
        for folder in SPECIAL_FOLDERS.values():
            candidate = folder / path_str
            if candidate.exists():
                self._open_with_default(str(candidate))
                return f"📄 Fichier ouvert : {candidate.name}"

        return f"❌ Fichier introuvable : '{path_str}'"

    def create_note(self, entities: Dict, raw: str) -> str:
        """Crée une note rapide sur le bureau"""
        content = entities.get("content", "").strip()

        if not content:
            return "Que voulez-vous noter ?"

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        desktop = SPECIAL_FOLDERS.get("Desktop", Path.home())
        note_file = desktop / f"Note_JARVIS_{timestamp}.txt"

        try:
            note_file.write_text(
                f"Note créée par JARVIS le {datetime.now().strftime('%d/%m/%Y à %H:%M')}\n"
                f"{'─' * 40}\n"
                f"{content}\n",
                encoding="utf-8"
            )
            logger.info(f"Note créée : {note_file}")

            # Ouvrir le fichier
            self._open_with_default(str(note_file))
            return f"📝 Note créée et ouverte : {note_file.name}"

        except Exception as e:
            logger.error(f"Erreur création note : {e}")
            return f"Impossible de créer la note : {e}"

    def _resolve_path(self, path_str: str) -> Path:
        """Résout un chemin (absolu, relatif, ou nom de dossier spécial)"""
        if not path_str:
            return None

        # Dossier spécial nommé directement
        if path_str in SPECIAL_FOLDERS:
            return SPECIAL_FOLDERS[path_str]

        # Chemin absolu
        p = Path(path_str)
        if p.is_absolute():
            return p

        # Chercher dans les dossiers spéciaux
        for special in SPECIAL_FOLDERS.values():
            candidate = special / path_str
            if candidate.exists():
                return candidate

        # Chemin relatif depuis Home
        return Path.home() / path_str

    def _open_in_explorer(self, path: str):
        """Ouvre un dossier dans l'explorateur de fichiers"""
        if platform.system() == "Windows":
            subprocess.Popen(["explorer.exe", path])
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def _open_with_default(self, path: str):
        """Ouvre un fichier avec l'application par défaut"""
        if platform.system() == "Windows":
            os.startfile(path)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
