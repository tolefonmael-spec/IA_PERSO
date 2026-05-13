"""
actions/app_actions.py
Ouverture d'applications Windows.
Stratégie robuste : registre Windows App Paths → PATH → Program Files → Start Menu
"""

import os
import subprocess
import glob
import platform
from pathlib import Path
from typing import Dict, Optional
from utils.logger import get_logger

logger = get_logger(__name__)

# ── Registre des alias connus ──────────────────────────────────────────────
REGISTRY: Dict[str, str] = {
    # Navigateurs
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "chromium": "chromium.exe",
    "firefox": "firefox.exe",
    "mozilla": "firefox.exe",
    "edge": "msedge.exe",
    "microsoft edge": "msedge.exe",
    "opera": "opera.exe",
    "brave": "brave.exe",
    # Éditeurs
    "vscode": "code.exe",
    "vs code": "code.exe",
    "code": "code.exe",
    "visual studio code": "code.exe",
    "notepad": "notepad.exe",
    "bloc-notes": "notepad.exe",
    "bloc notes": "notepad.exe",
    "notepad++": "notepad++.exe",
    "sublime": "sublime_text.exe",
    "pycharm": "pycharm64.exe",
    # Terminaux
    "cmd": "cmd.exe",
    "invite de commandes": "cmd.exe",
    "terminal": "wt.exe",
    "windows terminal": "wt.exe",
    "powershell": "powershell.exe",
    # Outils Windows natifs (cherchés dans System32)
    "calculatrice": "calc.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "paint": "mspaint.exe",
    "wordpad": "wordpad.exe",
    "registre": "regedit.exe",
    "regedit": "regedit.exe",
    "capture": "SnippingTool.exe",
    "outil de capture": "SnippingTool.exe",
    # Office
    "word": "WINWORD.EXE",
    "excel": "EXCEL.EXE",
    "powerpoint": "POWERPNT.EXE",
    "power point": "POWERPNT.EXE",
    "outlook": "OUTLOOK.EXE",
    "onenote": "ONENOTE.EXE",
    "access": "MSACCESS.EXE",
    "teams": "ms-teams.exe",
    "microsoft teams": "ms-teams.exe",
    # Communication
    "discord": "discord.exe",
    "slack": "slack.exe",
    "zoom": "zoom.exe",
    "skype": "skype.exe",
    "telegram": "telegram.exe",
    "whatsapp": "whatsapp.exe",
    # Media
    "spotify": "spotify.exe",
    "vlc": "vlc.exe",
    "obs": "obs64.exe",
    "obs studio": "obs64.exe",
    "audacity": "audacity.exe",
    # Gaming
    "steam": "steam.exe",
    "epic": "EpicGamesLauncher.exe",
    "epic games": "EpicGamesLauncher.exe",
    "battle.net": "Battle.net.exe",
    # Outils
    "7zip": "7zfm.exe",
    "7-zip": "7zfm.exe",
    "winrar": "winrar.exe",
    "filezilla": "filezilla.exe",
    "putty": "putty.exe",
    "gimp": "gimp.exe",
    "blender": "blender.exe",
    "figma": "figma.exe",
}

# Dossiers de recherche
SEARCH_ROOTS = [
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs"),
    os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
    os.path.join(os.environ.get("PROGRAMDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
]

# Articles et mots parasites à supprimer du nom d'app détecté
APP_STOPWORDS_RE = [
    r"^\s*une?\s+", r"^\s*des?\s+", r"^\s*la\s+", r"^\s*le\s+", r"^\s*les\s+",
    r"\s*s'?il\s+(?:te|vous)\s+pla[iî]t\s*",
    r"\s*stp\s*", r"\s*svp\s*", r"\s*please\s*",
    r"\s*maintenant\s*", r"\s*vite\s*", r"\s*merci\s*", r"\s*ok\s*$",
]


class AppActions:

    def open_app(self, entities: Dict, raw: str) -> str:
        import re
        name = entities.get("app_name", "").strip().lower()

        # Nettoyer les articles et stopwords
        for sw in APP_STOPWORDS_RE:
            name = re.sub(sw, " ", name, flags=re.IGNORECASE).strip()

        if not name or len(name) < 2:
            return "Quel application voulez-vous ouvrir ?"

        # Bloquer les faux positifs évidents
        FALSE_POSITIVES = {"une video", "video", "un fichier", "quelque chose",
                           "ca", "ça", "truc", "machin", "application"}
        if name in FALSE_POSITIVES:
            return f"Je ne sais pas quelle application ouvrir. Précisez le nom."

        logger.info(f"Lancement demandé : '{name}'")

        # 1. Registre direct
        exe = REGISTRY.get(name)

        # 2. Registre partiel (ex: "power" → "powerpoint")
        if not exe:
            for key, val in REGISTRY.items():
                if name in key or key in name:
                    exe = val
                    break

        # 3. Nom brut
        if not exe:
            exe = name if name.endswith(".exe") else name + ".exe"

        # Essai 1 : registre Windows App Paths (le plus fiable)
        real_path = self._lookup_app_paths(exe)
        if real_path:
            ok, msg = self._launch(real_path, name)
            if ok:
                return msg

        # Essai 2 : ShellExecute direct (utilise le PATH Windows)
        ok, msg = self._launch_shell(exe, name)
        if ok:
            return msg

        # Essai 3 : chercher dans Program Files
        found = self._search_progfiles(name)
        if found:
            ok, msg = self._launch(found, name)
            if ok:
                return msg

        # Essai 4 : chercher dans Start Menu (.lnk)
        lnk = self._search_startmenu(name)
        if lnk:
            ok, msg = self._launch(lnk, name)
            if ok:
                return msg

        return (
            f"Je n'ai pas trouvé l'application « {name} ».\n"
            f"Vérifiez qu'elle est installée."
        )

    def _lookup_app_paths(self, exe: str) -> Optional[str]:
        """
        Cherche l'exécutable dans le registre Windows
        HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths
        C'est là que Chrome, Firefox, etc. s'enregistrent.
        """
        if platform.system() != "Windows":
            return None
        try:
            import winreg
            key_path = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe}"
            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                try:
                    with winreg.OpenKey(hive, key_path) as key:
                        path, _ = winreg.QueryValueEx(key, "")
                        path = path.strip('"')
                        if os.path.exists(path):
                            logger.info(f"App Paths trouvé : {path}")
                            return path
                except FileNotFoundError:
                    continue
        except Exception as e:
            logger.debug(f"App Paths lookup échec : {e}")
        return None

    def _launch(self, path: str, display: str) -> tuple:
        """Lance un chemin absolu via os.startfile"""
        try:
            os.startfile(path)
            return True, f"✅ {display.title()} lancé !"
        except Exception as e:
            logger.debug(f"startfile '{path}' échoué : {e}")
            # Essayer subprocess
            try:
                subprocess.Popen(
                    f'start "" "{path}"',
                    shell=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                return True, f"✅ {display.title()} lancé !"
            except Exception as e2:
                logger.debug(f"subprocess '{path}' échoué : {e2}")
                return False, str(e2)

    def _launch_shell(self, exe: str, display: str) -> tuple:
        """Lance via ShellExecute — Windows cherche dans PATH + App Paths"""
        if platform.system() != "Windows":
            return False, "non Windows"
        try:
            import ctypes
            ret = ctypes.windll.shell32.ShellExecuteW(None, "open", exe, None, None, 1)
            if ret > 32:
                return True, f"✅ {display.title()} lancé !"
            logger.debug(f"ShellExecute retour {ret} pour '{exe}'")
        except Exception as e:
            logger.debug(f"ShellExecute '{exe}' : {e}")
        return False, f"ShellExecute échec"

    def _search_progfiles(self, name: str) -> Optional[str]:
        name_glob = "*" + name.replace(" ", "*") + "*.exe"
        for root in SEARCH_ROOTS:
            if not os.path.isdir(root):
                continue
            for result in glob.glob(os.path.join(root, "**", name_glob), recursive=True):
                bn = os.path.basename(result).lower()
                if not any(x in bn for x in ["uninstall", "setup", "update", "helper", "crash"]):
                    logger.info(f"Program Files : {result}")
                    return result
        return None

    def _search_startmenu(self, name: str) -> Optional[str]:
        name_glob = "*" + name.replace(" ", "*") + "*.lnk"
        roots = [
            os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
            os.path.join(os.environ.get("PROGRAMDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
        ]
        for root in roots:
            if not os.path.isdir(root):
                continue
            for result in glob.glob(os.path.join(root, "**", name_glob), recursive=True):
                logger.info(f"Start Menu : {result}")
                return result
        return None
