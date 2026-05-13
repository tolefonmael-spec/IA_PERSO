"""
speech/recognizer.py
Reconnaissance vocale avec sounddevice + SpeechRecognition.
Remplace PyAudio qui ne supporte pas Python 3.14.
"""

import io
import wave
import threading
import numpy as np
from typing import Optional
from utils.logger import get_logger

logger = get_logger(__name__)

SAMPLE_RATE    = 16000   # Hz
CHANNELS       = 1
DTYPE          = "int16"
SILENCE_THRESH = 500     # amplitude RMS sous laquelle = silence
SILENCE_SECS   = 1.2     # secondes de silence pour stopper
MAX_SECS       = 10      # durée max d'enregistrement
WARMUP_SECS    = 0.3     # ignore les premières frames (bruit micro)


class SpeechRecognizer:
    """
    Capture audio via sounddevice, envoie à Google STT via SpeechRecognition.
    Aucune dépendance à PyAudio.
    """

    def __init__(self, engine: str = "google"):
        import sounddevice as sd
        import speech_recognition as sr
        self.sd = sd
        self.sr = sr
        self.recognizer = sr.Recognizer()
        self.engine = engine
        self._whisper_model = None

        if engine == "whisper":
            self._load_whisper()

        logger.info(f"SpeechRecognizer (sounddevice) initialisé — moteur : {engine}")

    def _load_whisper(self):
        try:
            import whisper
            self._whisper_model = whisper.load_model("base")
            logger.info("Modèle Whisper chargé.")
        except ImportError:
            logger.warning("Whisper non installé, bascule sur Google STT.")
            self.engine = "google"

    def listen_once(self, timeout: int = 5, phrase_time_limit: int = MAX_SECS) -> Optional[str]:
        """
        Écoute depuis le micro via sounddevice.
        Détection automatique du silence pour stopper l'enregistrement.
        Retourne le texte reconnu, ou None.
        """
        logger.info("Démarrage enregistrement sounddevice...")

        frames      = []
        silence_cnt = 0
        warmup_cnt  = 0
        talking     = False
        stop_event  = threading.Event()

        sr_per_chunk = SAMPLE_RATE // 10   # chunks de 100ms
        silence_chunks = int(SILENCE_SECS * 10)
        warmup_chunks  = int(WARMUP_SECS  * 10)
        max_chunks     = phrase_time_limit * 10

        def callback(indata, frame_count, time_info, status):
            nonlocal silence_cnt, warmup_cnt, talking

            chunk = indata[:, 0].copy()
            rms   = int(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))

            # Ignorer le bruit de démarrage
            warmup_cnt += 1
            if warmup_cnt <= warmup_chunks:
                return

            frames.append(chunk)

            if rms > SILENCE_THRESH:
                talking    = True
                silence_cnt = 0
            elif talking:
                silence_cnt += 1
                if silence_cnt >= silence_chunks:
                    stop_event.set()

            if len(frames) >= max_chunks:
                stop_event.set()

        with self.sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype=DTYPE,
            blocksize=sr_per_chunk,
            callback=callback
        ):
            # Attendre que quelqu'un parle (timeout)
            start_wait = threading.Event()
            import time
            t0 = time.time()
            while not talking and not stop_event.is_set():
                time.sleep(0.05)
                if time.time() - t0 > timeout:
                    logger.info("Timeout — rien entendu.")
                    return None

            # Puis attendre la fin de la parole
            stop_event.wait(timeout=phrase_time_limit + 2)

        if not frames:
            return None

        # Convertir en WAV en mémoire
        audio_data = np.concatenate(frames)
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(2)           # int16 = 2 bytes
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(audio_data.tobytes())
        wav_buffer.seek(0)

        # SpeechRecognition via AudioData (sans PyAudio)
        audio = self.sr.AudioData(
            wav_buffer.read(),
            sample_rate=SAMPLE_RATE,
            sample_width=2
        )

        return self._transcribe(audio)

    def _transcribe(self, audio) -> Optional[str]:
        try:
            if self.engine == "whisper" and self._whisper_model:
                return self._transcribe_whisper(audio)
            return self._transcribe_google(audio)
        except Exception as e:
            logger.error(f"Erreur transcription : {e}")
            return None

    def _transcribe_google(self, audio) -> Optional[str]:
        try:
            text = self.recognizer.recognize_google(audio, language="fr-FR")
            logger.info(f"Reconnu (Google) : '{text}'")
            return text
        except self.sr.UnknownValueError:
            logger.info("Parole non reconnue.")
            return None
        except self.sr.RequestError as e:
            logger.error(f"Erreur API Google : {e}")
            raise

    def _transcribe_whisper(self, audio) -> Optional[str]:
        import tempfile, os
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio.get_wav_data())
                tmp = f.name
            result = self._whisper_model.transcribe(tmp, language="fr")
            os.unlink(tmp)
            text = result.get("text", "").strip()
            logger.info(f"Reconnu (Whisper) : '{text}'")
            return text or None
        except Exception as e:
            logger.error(f"Erreur Whisper : {e}")
            return None
