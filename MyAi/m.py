import cv2
import threading
import time
import json
import os
from datetime import datetime
from collections import deque, Counter
import requests
from ultralytics import YOLO

# استيراد الأدوات من مشروعك
from brain.think import process as brain_process
from memory.store import load, save, learn, find_learning
from personal_secretary import PersonalSecretary
from voice.mouth import speak
from voice.listener import listen

# =========================================================
# 🧠 النواة المعرفية الشاملة
# =========================================================
class GlobalKnowledgeBase:
    def __init__(self):
        self.automotive = {
            "Toyota": "رائدة الجودة والسيارات الهجينة.",
            "Tesla": "زعيمة السيارات الكهربائية والقيادة الذاتية.",
            "Mercedes": "رمز الفخامة والتقنيات المتطورة.",
            "Ferrari": "الأداء العالي والتصميم الإيطالي الرياضي."
        }
        self.economy = {
            "BTC": "العملة الرقمية الأولى، وتعتبر ملاذاً آمناً رقمياً.",
            "NVDA": "سهم شركة إنفيديا، المحرك الأساسي لأجهزة الذكاء الاصطناعي.",
            "Inflation": "التضخم هو انخفاض القوة الشرائية للعملة مقابل السلع.",
            "Diversification": "تنويع الاستثمار هو سر تقليل المخاطر المالية."
        }
        self.medical_psych = {
            "CBT": "العلاج المعرفي السلوكي: تقنية لتغيير الأفكار السلبية.",
            "Cortisol": "هرمون التوتر، يمكن تقليله بالتنفس العميق والرياضة.",
            "AI in Medicine": "يستخدم الذكاء الاصطناعي الآن لتشخيص الأمراض بدقة تفوق البشر."
        }

    def analyze_situation(self, text, seen_objects):
        text = text.lower()
        insights = []
        for obj in seen_objects:
            if obj == "car":
                insights.append("🚗 ملاحظة اقتصادية: قطاع السيارات يمر بتحول كهربائي شامل.")
            if obj == "cell phone":
                insights.append("📱 تقنية: الهواتف هي بوابة الاقتصاد الرقمي الحالي.")
        if any(w in text for w in ["سعر", "سهم", "مال", "استثمار"]):
            insights.append("📊 نصيحة مالية: الأسواق حالياً تتأثر بأسعار الفائدة ونمو الذكاء الاصطناعي.")
        if any(w in text for w in ["تعب", "قلق", "نفسية", "صحة"]):
            insights.append("🩺 دعم صحي: حاول ممارسة التأمل لمدة 5 دقائق لتقليل الكورتيزول.")
        return " ".join(insights) if insights else None

# =========================================================
# 🌍 خدمة الموقع الجغرافي
# =========================================================
class LocationService:
    def __init__(self):
        self.cache = {}
        self.last_update = 0
        self.refresh_interval = 120
    
    def get_location(self):
        now = time.time()
        if now - self.last_update < self.refresh_interval and self.cache:
            return self.cache
        try:
            response = requests.get("http://ip-api.com/json/", timeout=4)
            data = response.json()
            self.cache = {
                "city": data.get("city", "unknown"),
                "country": data.get("country", "unknown"),
                "lat": data.get("lat", 0),
                "lon": data.get("lon", 0)
            }
            self.last_update = now
            return self.cache
        except:
            return {"city": "unknown", "country": "unknown", "lat": 0, "lon": 0}
    
    def get_place_name(self, lat, lon):
        if not lat or not lon:
            return "unknown"
        try:
            url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"
            response = requests.get(url, headers={"User-Agent": "abdu"}, timeout=6)
            data = response.json()
            return data.get("display_name", "unknown")[:50]
        except:
            return "unknown"

# =========================================================
# 📸 خدمة حفظ اللقطات
# =========================================================
class SnapshotService:
    def __init__(self, save_dir="data/snapshots"):
        self.save_dir = save_dir
        self.last_capture = 0
        self.cooldown = 20
        os.makedirs(save_dir, exist_ok=True)
    
    def capture(self, frame, label=None):
        now = time.time()
        if now - self.last_capture < self.cooldown:
            return None
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"snapshot_{timestamp}_{label or 'auto'}.jpg"
        path = os.path.join(self.save_dir, filename)
        cv2.imwrite(path, frame)
        self.last_capture = now
        return path

# =========================================================
# 📊 خدمة تتبع الاتجاهات
# =========================================================
class TrendTracker:
    def __init__(self, history_size=30):
        self.history = deque(maxlen=history_size)
    
    def update(self, objects):
        counts = Counter(objects)
        self.history.append(counts)
    
    def get_trend(self, obj_type):
        if len(self.history) < 5:
            return "مستقر"
        recent = [h.get(obj_type, 0) for h in list(self.history)[-5:]]
        if all(recent[i] > recent[i+1] for i in range(len(recent)-1)):
            return "يتناقص 📉"
        elif all(recent[i] < recent[i+1] for i in range(len(recent)-1)):
            return "يزيد 📈"
        return "مستقر ➡️"
    
    def has_new_object(self, current_objects, previous_objects):
        current_set = set(current_objects)
        prev_set = set(previous_objects) if previous_objects else set()
        return current_set - prev_set

# =========================================================
# 🎛️ لوحة التحكم المرئية
# =========================================================
class ControlPanel:
    def __init__(self):
        self.buttons = {
            "mute": ("🎤 كتم", False),
            "vision": ("👁️ رؤية", True),
            "voice_mode": ("🎙️ صوت", False),
            "snapshot": ("📸 لقطة", False),
            "save": ("💾 حفظ", False),
            "quit": ("❌ خروج", False)
        }
        self.button_regions = {}
    
    def draw(self, state, message=""):
        panel = 400 * cv2.UMat(400, 400, cv2.CV_8UC3).get()
        panel[:] = (30, 30, 30)
        cv2.putText(panel, "ABDU CONTROL", (80, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)
        status = f"صوت: {'مكتوم' if state.get('muted') else 'مفعل'} | رؤية: {'تشغيل' if state.get('vision') else 'إيقاف'}"
        cv2.putText(panel, status, (20, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200,200,200), 1)
        x, y = 20, 90
        w, h = 170, 40
        for i, (key, (label, _)) in enumerate(self.buttons.items()):
            row, col = i // 2, i % 2
            bx, by = x + col * (w + 10), y + row * (h + 10)
            cv2.rectangle(panel, (bx, by), (bx+w, by+h), (60,60,60), -1)
            cv2.rectangle(panel, (bx, by), (bx+w, by+h), (100,100,100), 2)
            cv2.putText(panel, label, (bx+10, by+27), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
            self.button_regions[key] = (bx, by, bx+w, by+h)
        if message:
            cv2.putText(panel, message[:40], (20, 370), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,255,0), 1)
        return panel
    
    def handle_click(self, x, y):
        for key, (x1, y1, x2, y2) in self.button_regions.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return key
        return None

# =========================================================
# ⚙️ النظام الرئيسي المتطور
# =========================================================
class UltimateAssistant:
    def __init__(self):
        self.running = True
        self.muted = False
        self.vision_enabled = True
        self.voice_mode = False
        self.memory = load()
        self.model = YOLO("yolov8n.pt")
        self.knowledge = GlobalKnowledgeBase()
        self.location = LocationService()
        self.snapshot = SnapshotService()
        self.trends = TrendTracker()
        self.control = ControlPanel()
        
        self.last_objects = []
        self.last_frame = None
        self.last_health_check = time.time()
        self.last_speech_time = 0
        self.speech_cooldown = 8
        self.loc = {"city": "unknown", "country": "unknown", "lat": 0, "lon": 0}
        self.place = "unknown"
        
        self.control_window = "ABDU CONTROL"
        cv2.namedWindow(self.control_window)
        cv2.setMouseCallback(self.control_window, self._on_mouse, self)
    
    @staticmethod
    def _on_mouse(event, x, y, flags, self):
        if event == cv2.EVENT_LBUTTONDOWN:
            btn = self.control.handle_click(x, y)
            if btn == "mute":
                self.muted = not self.muted
            elif btn == "vision":
                self.vision_enabled = not self.vision_enabled
            elif btn == "voice_mode":
                self.voice_mode = not self.voice_mode
                if self.voice_mode:
                    threading.Thread(target=self._voice_loop, daemon=True).start()
            elif btn == "snapshot":
                if self.last_frame is not None:
                    path = self.snapshot.capture(self.last_frame, "manual")
                    if path: print(f"📸 تم حفظ: {path}")
            elif btn == "save":
                save(self.memory)
                print("💾 تم حفظ الذاكرة")
            elif btn == "quit":
                self.running = False
    
    def _voice_loop(self):
        while self.voice_mode and self.running:
            heard = listen(timeout=4, phrase_time_limit=7)
            if heard:
                reply = brain_process(heard, self.memory, seen_objects=self.last_objects)
                print(f"🤖 {reply}")
                if not self.muted:
                    speak(reply)
    
    def _speak_safe(self, text):
        now = time.time()
        if not self.muted and now - self.last_speech_time > self.speech_cooldown:
            speak(text)
            self.last_speech_time = now
    
    def _proactive_logic(self):
        while self.running:
            time.sleep(30)
            if time.time() - self.last_health_check > 3600:
                self.last_health_check = time.time()
                self._speak_safe("مرت ساعة، هل تريد استراحة؟")
    
    def run(self):
        print("🚀 تم تشغيل المساعد الشامل (النسخة المطورة)")
        print("📋 الأوامر: q=خروج, v=صوت, m=كتم, s=لقطة, c=حفظ")
        
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        threading.Thread(target=self._proactive_logic, daemon=True).start()
        
        last_location_update = 0
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                break
            
            self.last_frame = frame.copy()
            
            now = time.time()
            if now - last_location_update > 120:
                self.loc = self.location.get_location()
                self.place = self.location.get_place_name(self.loc.get("lat",0), self.loc.get("lon",0))
                last_location_update = now
            
            if self.vision_enabled:
                results = self.model.predict(frame, conf=0.5, verbose=False)[0]
                self.last_objects = [self.model.names[int(b.cls[0])] for b in results.boxes]
                frame = results.plot()
                
                self.trends.update(self.last_objects)
                
                new_objs = self.trends.has_new_object(self.last_objects, self.last_objects)
                if new_objs:
                    path = self.snapshot.capture(frame, ",".join(new_objs))
                    if path:
                        print(f"📸 رصد جديد: {new_objs}")
                
                if "person" in self.last_objects and len(self.last_objects) > 10:
                    self._speak_safe("منطقة مزدحمة، انتبه!")
            
            city = self.loc.get("city", "unknown")
            cv2.putText(frame, f"📍 {city}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)
            cv2.putText(frame, f"Objects: {len(self.last_objects)}", (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
            
            control_panel = self.control.draw({
                "muted": self.muted,
                "vision": self.vision_enabled
            })
            cv2.imshow(self.control_window, control_panel)
            cv2.imshow("ABDU ULTIMATE AI", frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                self.running = False
            elif key == ord('m'):
                self.muted = not self.muted
                print(f"🔈 الصوت: {'مكتوم' if self.muted else 'مفعل'}")
            elif key == ord('v'):
                threading.Thread(target=self._voice_loop, daemon=True).start()
            elif key == ord('s'):
                path = self.snapshot.capture(frame, "manual")
                if path: print(f"📸 تم حفظ: {path}")
            elif key == ord('c'):
                save(self.memory)
                print("💾 تم حفظ الذاكرة")
        
        cap.release()
        cv2.destroyAllWindows()
        save(self.memory)
        print("👋 تم إغلاق النظام")

    def proactive_logic(self):
        """نظام المبادرة: يتحدث من تلقاء نفسه بناءً على الموقف"""
        while self.running:
            time.sleep(600)
            if time.time() - self.last_health_check > 3600:
                speak("لقد مرت ساعة وأنت تعمل، ما رأيك باستراحة قصيرة لصحتك؟")
                self.last_health_check = time.time()

    def voice_command_handler(self):
        """معالج الأوامر الصوتية بالذكاء المدمج"""
        speak("أهلاً بك، أنا أسمعك وجاهز لتحليل أي موضوع.")
        query = listen()
        if not query: return
        smart_reply = self.knowledge.analyze_situation(query, self.last_objects)
        if not smart_reply:
            smart_reply = brain_process(query, self.memory, seen_objects=self.last_objects)
        print(f"🤖 المساعد الذكي: {smart_reply}")
        speak(smart_reply)

# =========================
# ChatEngine: Unified AI Engine
# =========================
class ChatEngine:
    def __init__(self, memory, secretary, brain, knowledge):
        self.memory = memory
        self.secretary = secretary
        self.brain = brain
        self.knowledge = knowledge

    def chat(self, user_input, seen_objects=None, context=None):
        # 1. Knowledge base reply
        reply = self.knowledge.analyze_situation(user_input, seen_objects or [])
        # 2. Secretary decision
        if not reply and hasattr(self.secretary, 'decide'):
            reply = self.secretary.decide(user_input, seen_objects or [], context or {})
        # 3. Brain process
        if not reply:
            reply = self.brain(user_input, self.memory, seen_objects=seen_objects)
        # 4. Save to memory
        if 'history' in self.memory:
            self.memory['history'].append({'input': user_input, 'reply': reply})
        else:
            self.memory['history'] = [{'input': user_input, 'reply': reply}]
        return reply

# =========================
# نقطة دخول موحدة (main)
# =========================
def main():
    memory = load()
    secretary = PersonalSecretary(memory)
    knowledge = GlobalKnowledgeBase()
    chat_engine = ChatEngine(memory, secretary, brain_process, knowledge)
    model = YOLO("yolov8n.pt")

    print("✅ نظام المحادثة الذكي المتكامل جاهز!")
    print("اكتب أو تحدث (أدخل نص أو اضغط v للصوت)")

    while True:
        user_input = input("🧑: ")
        if not user_input:
            print("🎤 استمع... (تحدث الآن)")
            user_input = listen()
        # تحليل الرؤية (اختياري)
        frame = None
        objects = []
        # إذا أردت تفعيل الكاميرا:
        # ret, frame = cap.read()
        # if ret:
        #     results = model.predict(frame, conf=0.5, verbose=False)[0]
        #     objects = [model.names[int(b.cls[0])] for b in results.boxes]
        reply = chat_engine.chat(user_input, seen_objects=objects)
        print(f"🤖: {reply}")
        speak(reply)
        save(memory)

if __name__ == "__main__":
    main()