"""
core/assistant.py
Orchestrateur central de Pépito.
"""
import threading
from PySide6.QtCore import QObject, Signal

from core.intent_engine import IntentEngine
from core.history import CommandHistory
from actions.executor import ActionExecutor
from utils.custom_commands import CustomCommandLoader
from utils.logger import get_logger

logger = get_logger(__name__)


class AssistantCore(QObject):
    response_ready   = Signal(str)
    status_changed   = Signal(str)
    listening_started = Signal()
    listening_stopped = Signal()
    wake_detected    = Signal()   # "Pépito dis-moi !"
    sleep_detected   = Signal()   # "Pépito attends"

    def __init__(self):
        super().__init__()
        self.intent_engine   = IntentEngine()
        self.executor        = ActionExecutor()
        self.history         = CommandHistory()
        self.custom_commands = CustomCommandLoader()

        for action_type in ["custom_open_app", "custom_open_url",
                            "custom_open_folder", "custom_run_command", "custom_respond"]:
            self.executor.register(action_type, self.custom_commands.execute_custom)

        self._stt = None
        self._tts = None
        self._stop_event = threading.Event()
        self._continuous_listening = False

        threading.Thread(target=self._init_tts, daemon=True).start()

    def _init_tts(self):
        try:
            from tts.engine import TTSEngine
            self._tts = TTSEngine()
            logger.info("TTS initialisé.")
        except Exception as e:
            logger.warning(f"TTS indisponible : {e}")

    def _init_stt(self) -> bool:
        try:
            from speech.recognizer import SpeechRecognizer
            self._stt = SpeechRecognizer()
            logger.info("STT initialisé.")
            return True
        except Exception as e:
            logger.warning(f"STT indisponible : {e}")
            return False

    def process_command(self, text: str):
        threading.Thread(target=self._process, args=(text,), daemon=True).start()

    def _process(self, text: str):
        try:
            logger.info(f"Commande : '{text}'")
            self.history.save(text)

            # Commandes custom en priorité
            custom = self.custom_commands.match(text)
            intent = custom if custom else self.intent_engine.detect(text)

            logger.info(f"Intent : {intent['type']}")

            # Wake / Sleep → signal vers la fenêtre
            if intent["type"] == "pepito_wake":
                response = self.executor.execute(intent, text)
                self.response_ready.emit(response)
                self.wake_detected.emit()
                return

            if intent["type"] == "pepito_sleep":
                response = self.executor.execute(intent, text)
                self.response_ready.emit(response)
                self.sleep_detected.emit()
                return

            response = self.executor.execute(intent, text)

            if self._tts and response:
                threading.Thread(target=self._speak, args=(response,), daemon=True).start()

            self.response_ready.emit(response or "Action exécutée.")

        except Exception as e:
            logger.error(f"Erreur process : {e}", exc_info=True)
            self.response_ready.emit(f"Erreur : {str(e)}")

    def _speak(self, text: str):
        try:
            if self._tts:
                self._tts.speak(text)
        except Exception as e:
            logger.warning(f"Erreur TTS : {e}")

    def start_listening(self):
        if not hasattr(self, '_stt_thread') or not (self._stt_thread and self._stt_thread.is_alive()):
            self._stop_event.clear()
            self.listening_started.emit()
            self._stt_thread = threading.Thread(target=self._listen_once, daemon=True)
            self._stt_thread.start()

    def _listen_once(self):
        try:
            if self._stt is None:
                if not self._init_stt():
                    self.response_ready.emit("Reconnaissance vocale indisponible. Installez PyAudio.")
                    self.listening_stopped.emit()
                    return

            self.status_changed.emit("Parlez maintenant...")
            text = self._stt.listen_once()

            self.listening_stopped.emit()

            if text:
                logger.info(f"Vocal reconnu : '{text}'")
                self._process(text)
            else:
                self.response_ready.emit("Je n'ai rien entendu. Réessayez.")

        except Exception as e:
            logger.error(f"Erreur écoute : {e}", exc_info=True)
            self.listening_stopped.emit()
            self.response_ready.emit(f"Erreur micro : {str(e)}")

    def stop_listening(self):
        self._stop_event.set()
        self.listening_stopped.emit()

    def shutdown(self):
        self.stop_listening()
        if self._tts:
            try:
                self._tts.stop()
            except Exception:
                pass
        logger.info("Pépito arrêté.")
