import logging
import threading
from typing import Optional

import pyttsx3
import speech_recognition as sr

from app.config import settings
from app.core.interfaces import IVoiceProvider

logger = logging.getLogger(__name__)


class VoiceService(IVoiceProvider):
    _engine: Optional[pyttsx3.Engine] = None
    _engine_lock = threading.Lock()

    def __init__(self):
        self._language = settings.STT_LANGUAGE
        self._timeout = settings.STT_TIMEOUT
        self._phrase_limit = settings.STT_PHRASE_LIMIT
        self._tts_rate = settings.TTS_RATE
        self._tts_volume = settings.TTS_VOLUME
        self._current_language = "en"

    def speak(self, text: str) -> None:
        if not text:
            return
        try:
            engine = self._get_engine()
            engine.say(text)
            engine.runAndWait()
        except RuntimeError as e:
            logger.warning(f"TTS runtime error (loop may not be running): {e}")
        except Exception as e:
            logger.error(f"TTS error: {e}")

    def speak_in_language(self, text: str, language: str = "en") -> None:
        self._current_language = language
        self.speak(text)

    def listen(self, timeout: Optional[int] = None, phrase_limit: Optional[int] = None) -> str:
        r = sr.Recognizer()
        t = timeout if timeout is not None else self._timeout
        pl = phrase_limit if phrase_limit is not None else self._phrase_limit

        try:
            with sr.Microphone() as source:
                r.adjust_for_ambient_noise(source, duration=0.5)
                logger.debug("Listening for voice input...")
                audio = r.listen(source, timeout=t, phrase_time_limit=pl)
        except sr.WaitTimeoutError:
            logger.debug("Listening timed out")
            return ""
        except OSError as e:
            logger.error(f"Microphone not available: {e}")
            return ""

        try:
            lang_map = {"en": "en-US", "hi": "hi-IN", "mr": "mr-IN"}
            stt_lang = lang_map.get(self._current_language, self._language)
            text = r.recognize_google(audio, language=stt_lang)
            logger.info(f"Recognized: {text}")
            return text.lower()
        except sr.UnknownValueError:
            logger.debug("Could not understand audio")
            return ""
        except sr.RequestError as e:
            logger.error(f"Speech recognition service error: {e}")
            return ""

    def parse_command(self, text: str) -> dict:
        text = text.lower().strip()
        commands = {
            "compose": ["compose", "send", "new mail", "write", "new email"],
            "inbox": ["inbox", "check", "read mail", "messages", "read email"],
            "delete": ["delete", "remove", "trash"],
            "search": ["search", "find", "look for", "show me"],
            "reply": ["reply", "respond", "answer"],
            "settings": ["settings", "preferences", "config", "language"],
            "help": ["help", "options", "menu", "what can i say"],
            "logout": ["logout", "exit", "quit", "sign out", "goodbye"],
        }
        for action, triggers in commands.items():
            if any(word in text for word in triggers):
                return {"action": action}
        return {"action": "unknown"}

    @classmethod
    def _get_engine(cls) -> pyttsx3.Engine:
        with cls._engine_lock:
            if cls._engine is None:
                engine = pyttsx3.init()
                engine.setProperty("rate", settings.TTS_RATE)
                engine.setProperty("volume", settings.TTS_VOLUME)
                cls._engine = engine
            return cls._engine

    @classmethod
    def cleanup(cls) -> None:
        with cls._engine_lock:
            if cls._engine is not None:
                try:
                    cls._engine.stop()
                except Exception:
                    pass
                cls._engine = None
