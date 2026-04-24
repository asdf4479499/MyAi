"""
Shared voice utilities for TTS initialization and speaking.
"""

from __future__ import annotations


def init_tts_engine(rate: int = 150, volume: float = 1.0):
    """
    Initialize and configure pyttsx3 engine safely.
    Returns:
        tuple: (engine_or_none, is_available)
    """
    try:
        import pyttsx3

        engine = pyttsx3.init()
        engine.setProperty("rate", rate)
        engine.setProperty("volume", volume)
        return engine, True
    except Exception as exc:
        print(f"⚠️ pyttsx3 غير متاح: {exc}")
        return None, False


def speak_text(text: str, engine, is_available: bool, prefix: str = "🔊 AI يقول: "):
    """
    Print and speak text if TTS is available.
    """
    print(f"{prefix}{text}")

    if not (is_available and engine is not None):
        print("💡 (الصوت معطل - النص يظهر فقط)")
        return

    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as exc:
        print(f"❌ خطأ في تشغيل الصوت: {exc}")
