"""
🎤 Voice Listener - استقبال الصوت (محسّن بالذكاء الاصطناعي)
"""

try:
    import speech_recognition as sr
    import sounddevice as sd
    import numpy as np
    import threading
    import queue
    SR_AVAILABLE = True
    print("✅ مكتبات الصوت تم تحميلها بنجاح")
except ImportError as e:
    sr = None
    sd = None
    SR_AVAILABLE = False
    print(f"⚠️ خطأ في تحميل مكتبات الصوت: {e}")


# =========================
# 🧠 معالج الصوت الذكي
# =========================
class AudioProcessor:
    """معالج الصوت بالذكاء الاصطناعي"""
    
    def __init__(self):
        self.energy_threshold = 3000  # حساسية قابلة للتعديل
        self.noise_level = 0
        self.calibration_samples = []
    
    def calibrate(self, recognizer, source, duration=1.5):
        """معايرة الميكروفون للضوضاء المحيطة"""
        print("   🎛️ جاري معايرة الميكروفون...")
        recognizer.adjust_for_ambient_noise(source, duration=duration)
        self.noise_level = recognizer.energy_threshold
        print(f"   ✅ مستوى الضوضاء: {self.noise_level}")
    
    def enhance_audio(self, audio):
        """تحسين جودة الصوت (placeholder للتعميق المستقبلي)"""
        # يمكن إضافة معالجة متقدمة للصوت هنا
        return audio
    
    def is_speech(self, recognizer, audio):
        """التحقق مما إذا كان هناك كلام في الصوت"""
        try:
            # محاولة التعرف على أي كلام
            recognizer.recognize_google(audio, language="ar-SA")
            return True
        except:
            return False


# مثيل لمعالج الصوت
audio_processor = AudioProcessor()


# =========================
# 🎧 الاستماع المحسّن
# =========================
def listen(timeout=5, phrase_time_limit=7, language="ar-SA", verbose=True):
    """
    🎧 الاستماع من الميكروفون وتحويل الكلام إلى نص
    
    Args:
        timeout: الوقت لانتظار بدء الكلام (ثانية)
        phrase_time_limit: مدة الكلام القصوى (ثانية)
        language: لغة التعرف (افتراضي: العربية)
        verbose: عرض رسائل تفصيلية
    
    Returns:
        النص المعروف أو None في حالة الخطأ
    """
    if not SR_AVAILABLE:
        if verbose:
            print("❌ مكتبات الصوت غير متوفرة")
        return None

    recognizer = sr.Recognizer()
    recognizer.energy_threshold = audio_processor.energy_threshold
    recognizer.pause_threshold = 0.8  # وقت التوقف قبل اعتبار الكلام منتهي
    recognizer.phrase_threshold = 0.3  # حد التعرف على العبارة
    
    # محاولة الوصول للميكروفون
    try:
        if verbose:
            print("🎙️ سمعني الآن... (تحدث بوضوح)")
        
        with sr.Microphone() as source:
            # معايرة تلقائية
            audio_processor.calibrate(recognizer, source, duration=1)
            
            if verbose:
                print("   ⏳ استمع جاري...")
            
            audio = recognizer.listen(
                source, 
                timeout=timeout, 
                phrase_time_limit=phrase_time_limit
            )
            
            if verbose:
                print("   ✅ تم التقاط الصوت، جاري معالجة...")
            
            # تحسين الصوت
            audio = audio_processor.enhance_audio(audio)
            
    except sr.RequestError as e:
        if verbose:
            print(f"   ❌ خطأ في الجهاز: {e}")
        return None
    except sr.UnknownValueError:
        if verbose:
            print("   ⚠️  لم أفهم. حاول مرة أخرى بوضوح أكثر.")
        return None
    except TimeoutError:
        if verbose:
            print("   ⏱️  انتهى الوقت بدون أن أسمع كلام")
        return None
    except Exception as e:
        if verbose:
            print(f"   ❌ خطأ في الاستماع: {e}")
        return None

    # محاولة التعرف على النص
    try:
        if verbose:
            print("   🔄 جاري تحويل الصوت إلى نص...")
        
        # محاولة العربية أولاً
        try:
            text = recognizer.recognize_google(audio, language="ar-SA")
            if verbose:
                print(f"   ✅ النص: {text}")
            return text
        except:
            # محاولة الإنجليزية كاحتياط
            try:
                text = recognizer.recognize_google(audio, language="en-US")
                if verbose:
                    print(f"   ✅ النص (إنجليزي): {text}")
                return text
            except:
                pass
        
        # محاولة بدون تحديد اللغة
        text = recognizer.recognize_google(audio)
        if verbose:
            print(f"   ✅ النص: {text}")
        return text
        
    except sr.UnknownValueError:
        if verbose:
            print("   ❌ لم أتمكن من فهم ما قلت (الصوت غير واضح)")
        return None
        
    except sr.RequestError as e:
        if verbose:
            print(f"   ❌ خطأ في الاتصال بـ Google API")
            print(f"   💡 تأكد من أن لديك اتصال إنترنت: {e}")
        return None
        
    except Exception as e:
        if verbose:
            print(f"   ❌ خطأ غير متوقع: {e}")
        return None


# =========================
# 🎤 وضع الاستماع المستمر
# =========================
class ContinuousListener:
    """استماع مستمر في الخلفية"""
    
    def __init__(self, callback=None, language="ar-SA"):
        self.callback = callback
        self.language = language
        self.running = False
        self.recognizer = sr.Recognizer() if SR_AVAILABLE else None
        self.audio_queue = queue.Queue()
    
    def start(self):
        """بدء الاستماع المستمر"""
        if not SR_AVAILABLE:
            print("❌ مكتبات الصوت غير متوفرة")
            return
        
        self.running = True
        threading.Thread(target=self._listen_loop, daemon=True).start()
        print("🎤 بدء الاستماع المستمر في الخلفية...")
    
    def stop(self):
        """إيقاف الاستماع"""
        self.running = False
        print("🛑 تم إيقاف الاستماع المستمر")
    
    def _listen_loop(self):
        """حلقة الاستماع المستمرة"""
        while self.running:
            try:
                with sr.Microphone() as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=5)
                    
                    # التعرف على النص
                    text = self.recognizer.recognize_google(audio, language=self.language)
                    
                    if text and self.callback:
                        self.callback(text)
                        
            except sr.UnknownValueError:
                continue
            except Exception as e:
                if self.running:
                    print(f"   ⚠️ خطأ في الاستماع: {e}")
                continue


# =========================
# 🔄 دالة مساعدة للاختبار
# =========================
def test_microphone():
    """اختبار الميكروفون"""
    if not SR_AVAILABLE:
        print("❌ مكتبات الصوت غير متوفرة")
        return False
    
    try:
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            print("🎤 جاري اختبار الميكروفون...")
            recognizer.adjust_for_ambient_noise(source, duration=1)
            audio = recognizer.listen(source, timeout=2, phrase_time_limit=2)
            text = recognizer.recognize_google(audio, language="ar-SA")
            print(f"✅ الميكروفون يعمل! قلت: {text}")
            return True
    except Exception as e:
        print(f"❌ خطأ في الميكروفون: {e}")
        return False