"""Text-to-speech helper using pyttsx3 for system voice output."""

from __future__ import annotations

import pyttsx3
from typing import Optional


class VoiceEngine:
    """Wrapper around pyttsx3 for text-to-speech functionality."""

    def __init__(self) -> None:
        """Initialize the TTS engine."""
        self._engine: Optional[pyttsx3.Engine] = None
        self._initialized = False

    def _get_engine(self) -> pyttsx3.Engine:
        """Lazy initialization of the TTS engine."""
        if not self._initialized:
            try:
                self._engine = pyttsx3.init()
                self._initialized = True
            except Exception as e:
                print(f"[WARN] Failed to initialize TTS engine: {e}", file=__import__("sys").stderr)
                self._initialized = False
        return self._engine

    def speak(self, text: str) -> None:
        """Speak the given text using system voice.

        Parameters
        ----------
        text:
            The text to speak aloud.
        """
        if not text:
            return

        engine = self._get_engine()
        if engine is None:
            return

        try:
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            print(f"[WARN] Failed to speak: {e}", file=__import__("sys").stderr)

    def speak_async(self, text: str) -> None:
        """Speak the given text asynchronously (non-blocking).

        Parameters
        ----------
        text:
            The text to speak aloud.
        """
        if not text:
            return

        engine = self._get_engine()
        if engine is None:
            return

        try:
            engine.say(text)
        except Exception as e:
            print(f"[WARN] Failed to queue speech: {e}", file=__import__("sys").stderr)


# Global voice engine instance for convenience.
_voice_engine: Optional[VoiceEngine] = None


def get_voice_engine() -> VoiceEngine:
    """Get or create the global voice engine instance."""
    global _voice_engine
    if _voice_engine is None:
        _voice_engine = VoiceEngine()
    return _voice_engine


def speak(text: str) -> None:
    """Convenience function to speak text using the global voice engine.

    Parameters
    ----------
    text:
        The text to speak aloud.
    """
    get_voice_engine().speak(text)


def speak_async(text: str) -> None:
    """Convenience function to speak text asynchronously using the global voice engine.

    Parameters
    ----------
    text:
        The text to speak aloud.
    """
    get_voice_engine().speak_async(text)
