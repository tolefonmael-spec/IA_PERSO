"""
tts/engine.py
Moteur de synthèse vocale (Text-To-Speech).
Utilise pyttsx3 (offline, Windows SAPI5).
"""

import threading
import queue
from typing import Optional
from utils.logger import get_logger

logger = get_logger(__name__)


class TTSEngine:
    """
    Moteur TTS basé sur pyttsx3.
    Fonctionne hors ligne via Windows SAPI5.
    Thread-safe via une file d'attente.
    """

    def __init__(self, rate: int = 175, volume: float = 0.9, voice_lang: str = "fr"):
        import pyttsx3
        self._engine = pyttsx3.init()
        self._engine.setProperty("rate", rate)
        self._engine.setProperty("volume", volume)
        self._set_french_voice()

        # File d'attente pour les messages TTS
        self._queue: queue.Queue = queue.Queue()
        self._running = True
        self._lock = threading.Lock()

        # Thread dédié pour éviter les conflits d'accès
        self._worker = threading.Thread(target=self._run_worker, daemon=True)
        self._worker.start()

        logger.info("TTSEngine initialisé.")

    def _set_french_voice(self):
        """Sélectionne une voix française si disponible"""
        try:
            voices = self._engine.getProperty("voices")
            for voice in voices:
                name_lower = voice.name.lower()
                lang = getattr(voice, "languages", [])
                if "fr" in name_lower or "french" in name_lower or any(
                    b"fr" in l for l in lang if isinstance(l, bytes)
                ):
                    self._engine.setProperty("voice", voice.id)
                    logger.info(f"Voix française sélectionnée : {voice.name}")
                    return
            logger.info("Voix française non trouvée, utilisation de la voix par défaut.")
        except Exception as e:
            logger.warning(f"Impossible de définir la voix : {e}")

    def speak(self, text: str):
        """Ajoute un texte à la file TTS"""
        if not text:
            return
        # Nettoyer les balises markdown pour le TTS
        clean = self._clean_for_speech(text)
        self._queue.put(clean)

    def _clean_for_speech(self, text: str) -> str:
        """Supprime les éléments non parlables (emojis, markdown, etc.)"""
        import re
        # Supprimer les emojis
        text = re.sub(r'[^\x00-\x7F\u00C0-\u024F\s]', '', text)
        # Supprimer le markdown
        text = re.sub(r'\*+', '', text)
        text = re.sub(r'#+\s*', '', text)
        text = re.sub(r'`+', '', text)
        text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
        # Limiter la longueur pour ne pas bloquer
        if len(text) > 300:
            text = text[:297] + "..."
        return text.strip()

    def _run_worker(self):
        """Thread worker qui lit les messages TTS séquentiellement"""
        while self._running:
            try:
                text = self._queue.get(timeout=0.5)
                with self._lock:
                    try:
                        self._engine.say(text)
                        self._engine.runAndWait()
                    except Exception as e:
                        logger.warning(f"Erreur TTS speak : {e}")
                self._queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Erreur worker TTS : {e}")

    def stop(self):
        """Arrête le moteur TTS proprement"""
        self._running = False
        try:
            with self._lock:
                self._engine.stop()
        except Exception:
            pass
