import sounddevice as sd
import wave
import tempfile
import speech_recognition as sr
try:
    from voice.common import init_tts_engine, speak_text
except ModuleNotFoundError:
    from common import init_tts_engine, speak_text

# =========================
# 🔊 الصوت
# =========================
engine, TTS_AVAILABLE = init_tts_engine(rate=150, volume=1.0)

def speak(text):
    speak_text(text, engine=engine, is_available=TTS_AVAILABLE, prefix="🤖: ")

# =========================
# 🎤 تسجيل صوت صحيح (PCM)
# =========================
def listen():
    fs = 16000
    seconds = 5

    print("🎙️ تكلم الآن...")

    recording = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait()

    # نحفظ بصيغة WAV صحيحة
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")

    with wave.open(temp_file.name, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit = 2 bytes
        wf.setframerate(fs)
        wf.writeframes(recording.tobytes())

    r = sr.Recognizer()

    try:
        with sr.AudioFile(temp_file.name) as source:
            audio = r.record(source)

        text = r.recognize_google(audio, language="ar-SA")
        print("🧑:", text)
        return text

    except Exception as e:
        print("❌ خطأ:", e)
        return ""

# =========================
# 🧠 رد بسيط
# =========================
def brain(text):
    if "اسمك" in text:
        return "أنا مساعدك الصوتي 😎"
    elif "السلام" in text:
        return "وعليكم السلام 👋"
    elif "خروج" in text:
        return "bye"
    else:
        return "سمعتك 👍 كمل"

# =========================
# 🚀 التشغيل
# =========================
print("🚀 بدأ النظام الصوتي")

while True:
    text = listen()

    if text == "":
        continue

    reply = brain(text)

    if reply == "bye":
        speak("مع السلامة 👋")
        break

    speak(reply)