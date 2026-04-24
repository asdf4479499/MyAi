#!/usr/bin/env python3
"""
🎙️ اختبار الميكروفون السريع
"""

import sys

print("🔍 اختبار الميكروفون...")
print("=" * 60)

# اختبار sounddevice
try:
    import sounddevice as sd
    devices = sd.query_devices()
    print("✅ sounddevice موجود")
    print(f"📊 عدد الأجهزة الصوتية: {len(devices)}")
    default_input = sd.default.device[0]
    print(f"🎙️  الميكروفون الافتراضي: {devices[default_input]['name']}")
except Exception as e:
    print(f"❌ خطأ في sounddevice: {e}")

print("=" * 60)

# اختبار SpeechRecognition
try:
    import speech_recognition as sr
    print("✅ SpeechRecognition موجود")
    
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 4000
    
    print("\n🎤 لنختبر الآن:")
    print("⏱️  لديك 5 ثوان لقول جملة باللغة العربية...")
    print("💡 قل مثلاً: 'مرحبا' أو 'اسمي عبدالله'")
    print("-" * 60)
    
    try:
        with sr.Microphone() as source:
            print("👂 استمع جاري...")
            recognizer.adjust_for_ambient_noise(source, duration=1)
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
            print("✅ تم التقاط الصوت")
            
            print("🔄 جاري التحليل...")
            text = recognizer.recognize_google(audio, language="ar-SA")
            print(f"\n✅ ✅ ✅ نجح! ✅ ✅ ✅")
            print(f"📝 النص المعروف: '{text}'")
            
    except sr.UnknownValueError:
        print("❌ لم أفهم ما قلت (الصوت غير واضح)")
    except sr.RequestError as e:
        print(f"❌ خطأ في Google API أو الإنترنت")
        print(f"   {e}")
    except TimeoutError:
        print("⏱️  انتهى الوقت بدون أن أسمع كلام")
    except Exception as e:
        print(f"❌ خطأ: {e}")
        
except ImportError:
    print("❌ SpeechRecognition غير مثبت")
    print("   قم بتشغيل: pip install SpeechRecognition")

print("=" * 60)
print("✅ انتهى الاختبار")

