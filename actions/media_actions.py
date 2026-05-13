"""
actions/media_actions.py — Touches media Windows (play/pause/next/prev)
"""
import platform
from typing import Dict
from utils.logger import get_logger
logger = get_logger(__name__)

VK_MEDIA_PLAY_PAUSE = 0xB3
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP       = 0xB2


class MediaActions:
    def _send_key(self, vk: int):
        if platform.system() == "Windows":
            import ctypes
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            ctypes.windll.user32.keybd_event(vk, 0, 2, 0)

    def pause(self, e: Dict, raw: str) -> str:
        self._send_key(VK_MEDIA_PLAY_PAUSE)
        return "⏸ Lecture mise en pause."

    def play(self, e: Dict, raw: str) -> str:
        self._send_key(VK_MEDIA_PLAY_PAUSE)
        return "▶️ Lecture reprise."

    def next_track(self, e: Dict, raw: str) -> str:
        self._send_key(VK_MEDIA_NEXT_TRACK)
        return "⏭ Piste suivante."

    def prev_track(self, e: Dict, raw: str) -> str:
        self._send_key(VK_MEDIA_PREV_TRACK)
        return "⏮ Piste précédente."
