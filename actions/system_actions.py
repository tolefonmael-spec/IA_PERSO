"""
actions/system_actions.py
Actions système Windows.
"""
import os, subprocess, platform
from typing import Dict
from utils.logger import get_logger

logger = get_logger(__name__)
IS_WIN = platform.system() == "Windows"


class SystemActions:

    def shutdown(self, e, raw) -> str:
        if IS_WIN:
            subprocess.Popen(["shutdown", "/s", "/t", "10"])
        return "⚠️ Le PC s'éteint dans 10 secondes. Tapez 'shutdown /a' dans cmd pour annuler."

    def restart(self, e, raw) -> str:
        if IS_WIN:
            subprocess.Popen(["shutdown", "/r", "/t", "10"])
        return "⚠️ Redémarrage dans 10 secondes."

    def lock(self, e, raw) -> str:
        if IS_WIN:
            subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
        return "🔒 Session verrouillée."

    def sleep(self, e, raw) -> str:
        if IS_WIN:
            subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0", "1", "0"])
        return "💤 Mise en veille..."

    def task_manager(self, e, raw) -> str:
        if IS_WIN:
            subprocess.Popen(["taskmgr.exe"])
        return "📊 Gestionnaire de tâches ouvert."

    def control_panel(self, e, raw) -> str:
        if IS_WIN:
            subprocess.Popen(["control.exe"])
        return "⚙️ Panneau de configuration ouvert."

    def file_explorer(self, e, raw) -> str:
        if IS_WIN:
            subprocess.Popen(["explorer.exe"])
        return "📁 Explorateur ouvert."

    def volume_up(self, e, raw) -> str:
        if IS_WIN:
            self._vk(0xAF)
        return "🔊 Volume augmenté."

    def volume_down(self, e, raw) -> str:
        if IS_WIN:
            self._vk(0xAE)
        return "🔉 Volume diminué."

    def volume_mute(self, e, raw) -> str:
        if IS_WIN:
            self._vk(0xAD)
        return "🔇 Son coupé / rétabli."

    def screenshot(self, e, raw) -> str:
        try:
            import datetime
            from pathlib import Path
            from PIL import ImageGrab
            desktop = Path.home() / "Desktop"
            if not desktop.exists():
                desktop = Path.home()
            fname = f"Pepito_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            img = ImageGrab.grab()
            img.save(str(desktop / fname))
            return f"📸 Capture sauvegardée sur le bureau : {fname}"
        except ImportError:
            if IS_WIN:
                import ctypes
                ctypes.windll.user32.keybd_event(0x2C, 0, 0, 0)
                ctypes.windll.user32.keybd_event(0x2C, 0, 2, 0)
            return "📸 Capture copiée dans le presse-papier."
        except Exception as ex:
            return f"Erreur capture : {ex}"

    def empty_trash(self, e, raw) -> str:
        if IS_WIN:
            try:
                import ctypes
                ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 1)
                return "🗑️ Corbeille vidée."
            except Exception as ex:
                return f"Impossible de vider la corbeille : {ex}"
        return "Disponible sur Windows uniquement."

    def get_ip(self, e, raw) -> str:
        try:
            import socket
            hostname = socket.gethostname()
            ip = socket.gethostbyname(hostname)
            return f"🌐 Adresse IP locale : {ip}"
        except Exception as ex:
            return f"Impossible de récupérer l'IP : {ex}"

    def check_internet(self, e, raw) -> str:
        try:
            import urllib.request
            urllib.request.urlopen("https://www.google.com", timeout=3)
            return "✅ Connexion internet active."
        except Exception:
            return "❌ Pas de connexion internet détectée."

    def _vk(self, code: int):
        import ctypes
        ctypes.windll.user32.keybd_event(code, 0, 0, 0)
        ctypes.windll.user32.keybd_event(code, 0, 2, 0)
