"""
=========================================================
🗣️ Voice Module - الصوت
=========================================================

💡 هذا الملف مسؤول عن:
- تحويل النص إلى صوت
- لاحقًا نربطه بـ TTS حقيقي (مثل pyttsx3 أو ElevenLabs)
=========================================================
"""

try:
    from voice.common import init_tts_engine, speak_text
except ModuleNotFoundError:
    from common import init_tts_engine, speak_text

engine, TTS_AVAILABLE = init_tts_engine(rate=150, volume=1.0)
print("TTS AVAILABLE:", TTS_AVAILABLE)

def speak(text):
    """
    🗣️ تحويل النص إلى صوت
    """

    speak_text(text, engine=engine, is_available=TTS_AVAILABLE, prefix="🔊 AI يقول: ")