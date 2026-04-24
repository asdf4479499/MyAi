import os
import threading
import time
import cv2
import logging
import queue
from collections import deque, Counter

# استيراد الأدوات من ملفاتك التي قمت برفعها
from brain.think import process as brain_process, auto_learn
from memory.store import load, save, learn, find_learning
from personal_secretary import PersonalSecretary
from voice.listener import listen
from voice.mouth import speak
from ultralytics import YOLO

# --- الإعدادات الفنية ---
CONFIG = {
    "MODEL_PATH": "yolov8n.pt",
    "CONFIDENCE": 0.5,
    "FRAME_SKIP": 2,  # معالجة إطار كل إطارين لتقليل ضغط CPU
    "SPEECH_COOLDOWN": 5,  # منع تكرار النطق المزعج
    "SNAPSHOT_DIR": "data/snapshots"
}

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class AIVisionAssistant:
    def __init__(self):
        # 1. المكونات الأساسية
        self.model = YOLO(CONFIG["MODEL_PATH"])
        self.memory_data = load()
        self.secretary = PersonalSecretary(self.memory_data)

        # 2. إدارة الحالة
        self.running = True
        self.vision_enabled = True
        self.muted = False
        self.voice_mode = False

        # 3. إدارة الرؤية والأجسام
        self.latest_frame = None
        self.detected_objects = []
        self.object_history = deque(maxlen=15)  # ذاكرة بصرية قصيرة المدى

        # 4. إدارة الصوت (طابور لمنع التداخل)
        self.speech_queue = queue.Queue()
        self.last_speech_time = 0

        # إنشاء المجلدات اللازمة
        os.makedirs(CONFIG["SNAPSHOT_DIR"], exist_ok=True)

        # بدء خيوط العمل (Threads)
        threading.Thread(target=self._speech_worker, daemon=True).start()
        logging.info("✅ نظام المساعد الذكي جاهز للعمل")

    # 👁️ محرك الرؤية (Vision Engine)
    def start_vision(self):
        cap = cv2.VideoCapture(0)
        # تحسينات الكاميرا لتقليل التقطيع
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        frame_idx = 0
        while self.running:
            ret, frame = cap.read()
            if not ret:
                logging.warning("⚠️ تعذر الوصول للكاميرا، إعادة المحاولة...")
                time.sleep(1)
                continue

            self.latest_frame = frame.copy()

            # معالجة YOLO فقط في الإطارات المحددة لتوفير الموارد
            if self.vision_enabled and frame_idx % CONFIG["FRAME_SKIP"] == 0:
                self._process_detection(frame)

            self._draw_ui(frame)
            cv2.imshow("ABDU AI CORE - SMART VISION", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'): break
            self._handle_keys(key)
            frame_idx += 1

        cap.release()
        cv2.destroyAllWindows()

    def _process_detection(self, frame):
        results = self.model.predict(frame, conf=CONFIG["CONFIDENCE"], verbose=False)[0]
        current_batch = []

        for box in results.boxes:
            label = self.model.names[int(box.cls[0])]
            current_batch.append(label)
            # رسم ذكي
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        self.detected_objects = current_batch
        self._analyze_context()

    # 🧠 منطق الذكاء والذاكرة (Intelligence Logic)
    def _analyze_context(self):
        """تحليل المشهد وفهمه قبل اتخاذ قرار بالنطق"""
        if not self.detected_objects: return

        obj_counts = Counter(self.detected_objects)
        scene_summary = ", ".join([f"{v} {k}" for k, v in obj_counts.items()])

        # تتبع الأجسام الجديدة لمنع التكرار المزعج
        current_set = set(self.detected_objects)
        prev_set = set(self.object_history[-1]) if self.object_history else set()

        new_items = current_set - prev_set
        if new_items:
            self.object_history.append(list(current_set))
            # التفاعل عند رؤية شيء جديد ومهم
            if "person" in new_items:
                self.say("أهلاً بك، لقد لاحظت وجودك.")
            elif len(new_items) > 1:
                self.say(f"أرى الآن: {scene_summary}")

    # 🎙️ محرك الصوت (Speech & Interaction)
    def say(self, text, force=False):
        if not self.muted:
            self.speech_queue.put((text, force))

    def _speech_worker(self):
        """خيط منفصل لمعالجة الصوت دون تعطيل الرؤية"""
        while self.running:
            text, force = self.speech_queue.get()
            now = time.time()
            if force or (now - self.last_speech_time > CONFIG["SPEECH_COOLDOWN"]):
                print(f"🤖 AI: {text}")
                speak(text)
                self.last_speech_time = time.time()
            self.speech_queue.task_done()

    def _handle_keys(self, key):
        if key == ord('m'):
            self.muted = not self.muted
            print(f"🔈 الصوت: {'مكتوم' if self.muted else 'مفعل'}")
        if key == ord('v'):
            threading.Thread(target=self._voice_command).start()

    def _voice_command(self):
        """الاستماع والرد باستخدام الملفات المرفقة"""
        self.say("نعم، أنا أسمعك", force=True)
        heard = listen()
        if heard:
            # استخدام brain_process من ملف think.py
            reply = brain_process(heard, self.memory_data, seen_objects=self.detected_objects)
            # التعلم التلقائي من المحادثة
            auto_learn(heard)
            self.say(reply, force=True)

    def _draw_ui(self, frame):
        """إضافة معلومات على الشاشة لتقليل الاعتماد على Terminal"""
        cv2.putText(frame, f"Objects: {len(self.detected_objects)} | Muted: {self.muted}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)


if __name__ == "__main__":
    assistant = AIVisionAssistant()
    try:
        assistant.start_vision()
    except Exception as e:
        logging.error(f"❌ خطأ فادح: {e}")
    finally:
        save(assistant.memory_data)
        print("💾 تم حفظ الذاكرة وإغلاق النظام.")