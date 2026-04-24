from __future__ import annotations

import logging
import os
import queue
import threading
import time
from collections import Counter, deque
from datetime import datetime

import cv2

import requests
from ultralytics import YOLO

from brain.think import process as brain_process
from memory.store import find_learning, learn, load, save
from personal_secretary import PersonalSecretary
from voice.listener import listen
from voice.mouth import speak
# --- الإعدادات الفنية ---
CONFIG = {
    "MODEL_PATH": "yolov8n.pt",
    "CONFIDENCE": 0.5,
    "FRAME_SKIP": 2,  # معالجة إطار كل إطارين لتقليل ضغط CPU
    "SPEECH_COOLDOWN": 5,  # منع تكرار النطق المزعج
    "SNAPSHOT_DIR": "data/snapshots"
}
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

LOCATION_REFRESH_SECONDS = 120
SPEECH_COOLDOWN_SECONDS = 8
DETECTION_CONFIDENCE = 0.5
INFERENCE_INTERVAL_FRAMES = 2
SNAPSHOT_DIR = os.path.join("data", "snapshots")
CONTROL_WINDOW = "ABDU CONTROL PANEL"
AUTO_CAPTURE_SECONDS = 20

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
def print_usage_guide():
    print("\n" + "=" * 70)
    print("📘 دليل الاستخدام السريع")
    print("- q: خروج")
    print("- s: حفظ الذاكرة")
    print("- p: إيقاف/تشغيل تحليل الرؤية")
    print("- m: كتم/إلغاء كتم الصوت")
    print("- v: أمر صوتي/محادثة صوتية لمرة واحدة")
    print("- x: تشغيل/إيقاف الوضع الصوتي المستمر")
    print("- t: محادثة كتابية من الطرفية")
    print("- c: التقاط صورة")
    print("- h: إظهار/إخفاء المساعدة على الشاشة")
    print("- r: بدء/إيقاف تشغيل النظام الرئيسي")
    print("مهم: الأزرار تعمل فقط عندما تكون نافذة الكاميرا هي النشطة")
    print("=" * 70 + "\n")


def print_control_console_help():
    print("\n" + "=" * 70)
    print("🕹️ لوحة التحكم الطرفية (اكتب أمر ثم Enter)")
    print("start         -> تشغيل النظام (رؤية/صوت تنبيهي)")
    print("stop          -> إيقاف النظام")
    print("detect on/off -> تشغيل/إيقاف تحليل الرؤية")
    print("voice on/off  -> تشغيل/إيقاف النطق")
    print("chat <text>   -> إرسال رسالة نصية للذكاء")
    print("learn k=v     -> تعليم مباشر (مثال: learn name=عبدالله)")
    print("save          -> حفظ الذاكرة")
    print("snapshot      -> حفظ لقطة من الكاميرا")
    print("cam on/off    -> تشغيل/إيقاف الكاميرا يدويًا")
    print("where         -> عرض موقعك الحالي")
    print("voice test    -> اختبار الصوت")
    print("brief         -> موجز السكرتير الذكي")
    print("help          -> عرض هذه القائمة")
    print("quit          -> إغلاق البرنامج")
    print("ملاحظة: تقدر تكتب جمل طبيعية بدون صيغة أمر، والنظام يفهم النية تلقائياً")
    print("=" * 70 + "\n")


def create_control_buttons():
    return [
        ("cam_on", "Camera ON"),
        ("cam_off", "Camera OFF"),
        ("start", "Start System"),
        ("stop", "Stop System"),
        ("detect_toggle", "Toggle Detection"),
        ("voice_toggle", "Toggle Voice"),
        ("voice_mode", "Voice Mode"),
        ("save", "Save Memory"),
        ("snapshot", "Snapshot"),
        ("brief", "Secretary Brief"),
        ("chat", "Chat Prompt"),
        ("learn", "Learn Prompt"),
        ("quit", "Quit"),
    ]


def draw_control_panel(state, last_message):
    panel = 255 * (cv2.UMat(520, 520, cv2.CV_8UC3).get())
    cv2.putText(panel, "ABDU Control Panel", (14, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2)
    cv2.putText(
        panel,
        f"System: {'ON' if state['system_enabled'] else 'STANDBY'}",
        (14, 56),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 120, 0),
        2,
    )
    cv2.putText(
        panel,
        f"Detection: {'ON' if state['running_detection'] else 'OFF'}  Voice: {'ON' if not state['muted'] else 'MUTED'}",
        (14, 78),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (40, 40, 40),
        1,
    )
    cv2.putText(
        panel,
        f"VoiceMode: {'ON' if state.get('voice_mode_active') else 'OFF'}",
        (14, 98),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (40, 40, 40),
        1,
    )

    regions = {}
    buttons = create_control_buttons()
    x0, y0 = 14, 116
    w, h = 240, 38
    gap_x, gap_y = 12, 10
    for idx, (action, label) in enumerate(buttons):
        row = idx // 2
        col = idx % 2
        x1 = x0 + col * (w + gap_x)
        y1 = y0 + row * (h + gap_y)
        x2 = x1 + w
        y2 = y1 + h
        cv2.rectangle(panel, (x1, y1), (x2, y2), (30, 30, 30), 2)
        cv2.putText(panel, label, (x1 + 10, y1 + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (20, 20, 20), 1)
        regions[action] = (x1, y1, x2, y2)

    cv2.putText(panel, "Last:", (14, 500), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(panel, last_message[:68], (58, 500), cv2.FONT_HERSHEY_SIMPLEX, 0.47, (80, 20, 20), 1)
    return panel, regions


def control_mouse_callback(event, x, y, _flags, context):
    if event != cv2.EVENT_LBUTTONDOWN:
        return
    regions = context["regions"]
    for action, (x1, y1, x2, y2) in regions.items():
        if x1 <= x <= x2 and y1 <= y <= y2:
            context["pending_actions"].append(action)
            break


def get_location():
    try:
        response = requests.get("http://ip-api.com/json/", timeout=4)
        return response.json()
    except requests.RequestException:
        return {}


def reverse_place(lat, lon):
    if not lat or not lon:
        return "unknown"
    try:
        url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json"
        response = requests.get(url, headers={"User-Agent": "abdu"}, timeout=6)
        data = response.json()
        return data.get("display_name", "unknown area")
    except requests.RequestException:
        return "unknown"


def scene_status(objects):
    people = objects.count("person")
    cars = objects.count("car")
    bikes = objects.count("motorcycle")
    traffic = cars + bikes

    if people > 15 and traffic > 10:
        return "ازدحام شديد 🚨"
    if traffic > 6:
        return "حركة مرور 🚗"
    if people > 6:
        return "منطقة مشاة 👣"
    if objects:
        return "نشاط متوسط"
    return "هادئ جداً 🌿"


def daily_advice(status):
    if "ازدحام" in status:
        return "الأفضل تتجنب الحركة الآن"
    if "مشاة" in status:
        return "منطقة مناسبة للمشي أو التسوق"
    if "هادئ" in status:
        return "وقت مناسب للراحة أو العمل"
    return "الوضع طبيعي"


def update_learning(memory_data, city, objects):
    vision_memory = memory_data.setdefault("vision_memory", {})
    city_data = vision_memory.setdefault(city, {"visits": 0, "objects": {}})
    city_data["visits"] += 1

    object_counter = Counter(objects)
    for name, count in object_counter.items():
        city_data["objects"][name] = city_data["objects"].get(name, 0) + count

    memory_data["last_seen"] = objects[:]


def ask_text_chat(memory_data, secretary, seen_objects, city="unknown", status="غير معروف"):
    user_text = input("🧑 اكتب رسالتك: ").strip()
    if not user_text:
        return
    reply = smart_chat_reply(user_text, memory_data, secretary, seen_objects=seen_objects, city=city, status=status)
    self_learn(memory_data, secretary, user_text, reply)
    print(f"🤖 {reply}")
    speak_safe(reply)


def normalize_arabic_text(text):
    cleaned = text.strip().lower()
    replacements = {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ة": "ه",
        "ى": "ي",
    }
    for src, dst in replacements.items():
        cleaned = cleaned.replace(src, dst)
    return cleaned


def save_snapshot(frame):
    if frame is None:
        return "لا يوجد إطار متاح حالياً"
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    filename = f"snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    path = os.path.join(SNAPSHOT_DIR, filename)
    cv2.imwrite(path, frame)
    return path


def speak_safe(text):
    import threading

    def speak_safe(text):
        def run():
            try:
                print("🔊 AI يقول:", text)
                speak(text)
            except Exception as e:
                print("❌ صوت خطأ:", e)

        threading.Thread(target=run, daemon=True).start()


def self_learn(memory_data, secretary, user_text, ai_reply):
    auto = memory_data.setdefault("auto_learning", {})
    auto["total_chats"] = auto.get("total_chats", 0) + 1
    auto["last_user_text"] = user_text
    auto["last_ai_reply"] = ai_reply

    words = [w for w in normalize_arabic_text(user_text).split() if len(w) >= 3]
    hot_words = auto.setdefault("hot_words", {})
    for word in words[:8]:
        hot_words[word] = hot_words.get(word, 0) + 1

    for key, value in extract_user_facts(user_text):
        if len(value.strip()) > 1:
            learn(key, value.strip())
    secretary.learn_from_chat(user_text, ai_reply)


def location_summary(loc, place_name):
    city = loc.get("city", "unknown")
    country = loc.get("country", "unknown")
    return f"📍 {city} - {country} | {place_name}"


def detect_command_intent(raw_cmd, normalized):
    """
    Flexible intent matcher so user is not restricted to strict commands.
    """
    command_phrases = {
        "start": ["start", "ابدا", "شغل النظام", "تشغيل النظام", "ابدأ"],
        "stop": ["stop", "وقف النظام", "ايقاف النظام", "وقف"],
        "cam on": ["cam on", "شغل الكاميرا", "افتح الكاميرا", "تشغيل الكاميرا"],
        "cam off": ["cam off", "سكر الكاميرا", "اقفل الكاميرا", "اغلق الكاميرا", "قفل الكاميرا"],
        "detect on": ["detect on", "شغل الرؤيه", "تشغيل الرؤيه"],
        "detect off": ["detect off", "وقف الرؤيه", "ايقاف الرؤيه"],
        "voice on": ["voice on", "شغل الصوت", "فك الكتم"],
        "voice off": ["voice off", "اكتم", "سكت الصوت", "اغلق الصوت"],
        "save": ["save", "احفظ", "حفظ"],
        "where": ["where", "وين انا", "موقعي", "مكاني", "الموقع"],
        "voice test": ["voice test", "اختبر الصوت", "اختبار الصوت", "جرب الصوت"],
        "snapshot": ["snapshot", "صوره", "التقط صوره", "لقطه"],
        "help": ["help", "مساعده", "تعليمات", "ساعدني"],
        "quit": ["quit", "قفل", "اغلق", "خروج", "انهاء"],
    }

    searchable = f"{raw_cmd.lower()} {normalized}"
    best = None
    best_score = 0
    for intent, phrases in command_phrases.items():
        score = sum(1 for phrase in phrases if phrase in searchable)
        if score > best_score:
            best = intent
            best_score = score
    if best:
        return best

    # Intent-by-keywords fallback: works with free natural sentences.
    words = set(normalized.split())

    def has_any(keys):
        return any(k in normalized or k in words for k in keys)

    if has_any(["كاميرا", "الكاميرا"]):
        if has_any(["شغل", "افتح", "تشغيل", "ابدا", "ابدأ"]):
            return "cam on"
        if has_any(["سكر", "قفل", "اقفل", "اغلق", "ايقاف", "وقف"]):
            return "cam off"

    if has_any(["صوت"]):
        if has_any(["شغل", "فك", "ارفع", "تشغيل"]):
            return "voice on"
        if has_any(["اكتم", "سكت", "اغلق", "خفض"]):
            return "voice off"

    if has_any(["رؤيه", "الرؤيه", "تحليل", "كشف"]):
        if has_any(["شغل", "ابدا", "ابدأ", "تشغيل"]):
            return "detect on"
        if has_any(["وقف", "ايقاف", "اطفي", "اقفل"]):
            return "detect off"

    if has_any(["وين", "موقعي", "مكاني", "الموقع", "اين"]):
        return "where"

    if has_any(["احفظ", "حفظ", "خزن", "تخزين"]):
        return "save"

    if has_any(["صوره", "لقطه", "التقاط", "صوّر", "صور"]):
        return "snapshot"

    if has_any(["مساعده", "تعليمات", "help"]):
        return "help"

    if has_any(["خروج", "انهاء", "اغلاق", "قفل", "quit"]):
        return "quit"

    return None


def extract_user_facts(user_text):
    normalized = normalize_arabic_text(user_text)
    facts = []

    if "اسمي" in normalized:
        parts = user_text.split()
        if parts:
            facts.append(("identity", parts[-1].strip()))
    if "عمري" in normalized:
        for token in user_text.split():
            if token.isdigit():
                facts.append(("age", token))
                break
    if "احب" in normalized:
        facts.append(("interest", user_text.strip()))
    if "اسكن" in normalized or "ساكن" in normalized:
        facts.append(("location", user_text.strip()))
    if "اعمل" in normalized or "وظيفتي" in normalized:
        facts.append(("job", user_text.strip()))
    return [(k, v) for k, v in facts if v]


def memory_hint(memory_data, user_text):
    normalized = normalize_arabic_text(user_text)
    hints = []

    for key in ["identity", "age", "location", "job", "interest"]:
        found, value = find_learning(key)
        if found and value:
            if key in ["identity", "age"] and any(w in normalized for w in ["اسم", "انا", "عمري", "مين"]):
                hints.append(f"{key}:{value}")
            if key in ["location", "job", "interest"] and any(w in normalized for w in ["وين", "مكاني", "شغل", "احب"]):
                hints.append(f"{key}:{value}")

    auto = memory_data.get("auto_learning", {})
    hot_words = auto.get("hot_words", {})
    if hot_words:
        top_words = sorted(hot_words.items(), key=lambda x: x[1], reverse=True)[:3]
        hints.append("hot_words:" + ",".join(word for word, _ in top_words))

    return " | ".join(hints[:3])


def learned_profile_map():
    profile = {}
    for key in ["identity", "age", "location", "job", "interest"]:
        found, value = find_learning(key)
        if found and value:
            profile[key] = value
    return profile


def smart_chat_reply(user_text, memory_data, secretary, seen_objects, city="unknown", status="غير معروف"):
    base_reply = brain_process(user_text, memory_data, seen_objects=seen_objects)
    hint = memory_hint(memory_data, user_text)
    profile = learned_profile_map()
    decision = secretary.personal_decision(user_text, city=city, status=status, learned_profile=profile)

    parts = [base_reply]
    if decision:
        parts.append(decision)
    if hint:
        parts.append(f"(ذاكرتي: {hint})")


        reply = "\n".join(parts)

        reply = reply.split("قراري الشخصي")[0]
        reply = reply.split("ذاكرتي")[0]

        return reply


def handle_voice_command(text, state, memory_data, frame):
    normalized = normalize_arabic_text(text)

    if any(cmd in normalized for cmd in ["اكتم", "سكت الصوت", "اغلق الصوت"]):
        state["muted"] = True
        return "تم كتم الصوت"

    if any(cmd in normalized for cmd in ["شغل الصوت", "فك الكتم", "الغ الكتم"]):
        state["muted"] = False
        return "تم تفعيل الصوت"

    if any(cmd in normalized for cmd in ["وقف الرؤيه", "اوقف الرؤيه", "ايقاف الرؤيه"]):
        state["running_detection"] = False
        return "تم ايقاف تحليل الرؤيه"

    if any(cmd in normalized for cmd in ["شغل الرؤيه", "تشغيل الرؤيه", "ابدا الرؤيه"]):
        state["running_detection"] = True
        return "تم تشغيل تحليل الرؤيه"

    if any(cmd in normalized for cmd in ["احفظ الذاكره", "حفظ الذاكره"]):
        save(memory_data)
        return "تم حفظ الذاكره"

    if any(cmd in normalized for cmd in ["التقط صوره", "صوره", "سكرين"]):
        snap_path = save_snapshot(frame)
        return f"تم حفظ صوره في {snap_path}"

    return None


def handle_console_command(command, state, memory_data, secretary, latest_frame, seen_objects):
    raw_cmd = command.strip()
    cmd = raw_cmd.lower()
    normalized = normalize_arabic_text(raw_cmd)
    intent = detect_command_intent(raw_cmd, normalized)
    if not cmd:
        return None

    if intent == "start":
        state["system_enabled"] = True
        state["muted"] = False
        return "✅ تم تشغيل النظام"

    if intent == "stop":
        state["system_enabled"] = False
        state["running_detection"] = False
        return "⏸️ تم إيقاف النظام"

    if intent == "cam on":
        state["camera_enabled"] = True
        return "📷 تم طلب تشغيل الكاميرا"

    if intent == "cam off":
        state["camera_enabled"] = False
        state["running_detection"] = False
        return "📷 تم إيقاف الكاميرا"

    if intent == "detect on":
        state["running_detection"] = True
        return "👁️ تم تشغيل تحليل الرؤية"

    if intent == "detect off":
        state["running_detection"] = False
        return "👁️ تم إيقاف تحليل الرؤية"

    if intent == "voice on":
        state["muted"] = False
        return "🔊 تم تفعيل الصوت"

    if intent == "voice off":
        state["muted"] = True
        return "🔇 تم كتم الصوت"

    if intent == "save":
        save(memory_data)
        return "💾 تم حفظ الذاكرة"

    if intent == "where":
        loc = state.get("location_cache", {})
        place_name = state.get("place_name_cache", "unknown")
        return location_summary(loc, place_name)

    if intent == "voice test":
        speak_safe("اختبار الصوت ناجح. انا معك.")
        return "🔊 تم اختبار الصوت"

    if cmd == "brief" or "سكرتير" in normalized:
        return secretary.brief()

    if intent == "snapshot":
        snap_path = save_snapshot(latest_frame)
        return f"📸 تم حفظ الصورة: {snap_path}"

    if cmd.startswith("chat "):
        user_text = raw_cmd[5:].strip()
        if not user_text:
            return "⚠️ اكتب نص بعد chat"
        reply = smart_chat_reply(
            user_text,
            memory_data,
            secretary,
            seen_objects=seen_objects,
            city=state.get("city_cache", "unknown"),
            status=state.get("status_cache", "غير معروف"),
        )
        self_learn(memory_data, secretary, user_text, reply)
        if not state["muted"]:
            speak_safe(reply)
        return f"🤖 {reply}"

    if cmd.startswith("learn "):
        payload = raw_cmd[6:].strip()
        if "=" not in payload:
            return "⚠️ الصيغة الصحيحة: learn key=value"
        key, value = payload.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key or not value:
            return "⚠️ key أو value فارغ"
        memory_data.setdefault("manual_learning", {})[key] = value
        save(memory_data)
        return f"🧠 تم التعلم: {key} = {value}"

    if intent == "help":
        print_control_console_help()
        return None

    if intent == "quit":
        state["should_exit"] = True
        return "👋 جاري الإغلاق..."

    # أي نص غير أمر يتم اعتباره محادثة مباشرة.
    reply = smart_chat_reply(
        raw_cmd,
        memory_data,
        secretary,
        seen_objects=seen_objects,
        city=state.get("city_cache", "unknown"),
        status=state.get("status_cache", "غير معروف"),
    )
    self_learn(memory_data, secretary, raw_cmd, reply)
    if not state["muted"]:
        speak_safe(reply)
    return f"🤖 {reply}"


def execute_control_action(action, state, memory_data, secretary, latest_frame, seen_objects):
    mapping = {
        "cam_on": "cam on",
        "cam_off": "cam off",
        "start": "start",
        "stop": "stop",
        "save": "save",
        "snapshot": "snapshot",
        "brief": "brief",
        "quit": "quit",
    }
    if action in mapping:
        return handle_console_command(mapping[action], state, memory_data, secretary, latest_frame, seen_objects)
    if action == "detect_toggle":
        return handle_console_command(
            "detect off" if state["running_detection"] else "detect on",
            state,
            memory_data,
            secretary,
            latest_frame,
            seen_objects,
        )
    if action == "voice_toggle":
        return handle_console_command(
            "voice on" if state["muted"] else "voice off",
            state,
            memory_data,
            secretary,
            latest_frame,
            seen_objects,
        )
    if action == "chat":
        return "⌨️ استخدم CTRL> ثم اكتب: chat رسالتك"
    if action == "learn":
        return "⌨️ استخدم CTRL> ثم اكتب: learn key=value"
    if action == "voice_mode":
        state["voice_mode_active"] = not state.get("voice_mode_active", False)
        return f"🎙️ الوضع الصوتي المستمر: {'تشغيل' if state['voice_mode_active'] else 'إيقاف'}"
    return None


def listen_voice_chat(memory_data, secretary, seen_objects, city="unknown", status="غير معروف"):
    heard = listen(timeout=5, phrase_time_limit=8)
    if not heard:
        return
    reply = smart_chat_reply(heard, memory_data, secretary, seen_objects=seen_objects, city=city, status=status)
    self_learn(memory_data, secretary, heard, reply)
    print(f"🤖 {reply}")
    speak_safe(reply)


def main():
    memory_data = load()
    memory_data.setdefault("history", [])
    memory_data.setdefault("vision_memory", {})
    memory_data.setdefault("last_seen", [])
    secretary = PersonalSecretary(memory_data)

    model = YOLO("yolov8n.pt")
    cap = None
    camera_window_open = False

    print("✅ النظام بدأ")
    print_usage_guide()
    print_control_console_help()
    print("ℹ️ الحالة الابتدائية: الكاميرا OFF | النظام STANDBY | الصوت ON")
    speak_safe("النظام جاهز. الكاميرا لن تعمل حتى تطلب تشغيلها.")

    running_detection = False
    muted = False
    last_voice_summary = ""
    last_speech_time = 0.0
    last_location_update = 0.0
    loc = {}
    place_name = "unknown"
    status = "بدء التشغيل..."
    advice = "انتظر تحليل المشهد"
    objects = []
    fps = 0.0
    last_fps_ts = time.time()
    frames_counter = 0
    frame_count = 0
    latest_frame = None
    voice_mode_active = False
    show_help_overlay = True
    last_control_message = "جاهز"
    last_auto_capture_time = 0.0
    last_seen_labels = set()

    state_lock = threading.Lock()
    state = {
        "system_enabled": False,
        "running_detection": running_detection,
        "muted": muted,
        "should_exit": False,
        "voice_mode_active": False,
        "camera_enabled": False,
        "location_cache": {},
        "place_name_cache": "unknown",
        "city_cache": "unknown",
        "status_cache": "غير معروف",
    }
    control_context = {"regions": {}, "pending_actions": []}

    def control_console_loop():
        while True:
            try:
                command = input("CTRL> ").strip()
            except EOFError:
                break
            except Exception:
                continue

            with state_lock:
                response = handle_console_command(command, state, memory_data, secretary, latest_frame, objects[:])
                should_exit = state["should_exit"]
                is_muted = state["muted"]
            if response:
                print(response)
                if response.startswith("🤖") and not is_muted:
                    pass
                if response.startswith("🤖"):
                    save(memory_data)
            if should_exit:
                break

    def voice_loop():
        while True:
            with state_lock:
                if not state["voice_mode_active"]:
                    break
            heard = listen(timeout=4, phrase_time_limit=7)
            if not heard:
                continue

            with state_lock:
                command_reply = handle_voice_command(heard, state, memory_data, latest_frame)
                if command_reply:
                    print(f"🤖 {command_reply}")
                    if not state["muted"]:
                        speak_safe(command_reply)
                    continue

                ai_reply = smart_chat_reply(
                    heard,
                    memory_data,
                    secretary,
                    seen_objects=objects[:],
                    city=state.get("city_cache", "unknown"),
                    status=state.get("status_cache", "غير معروف"),
                )
                self_learn(memory_data, secretary, heard, ai_reply)
                print(f"🤖 {ai_reply}")
                if not state["muted"]:
                    speak_safe(ai_reply)

    try:
        threading.Thread(target=control_console_loop, daemon=True).start()
        cv2.namedWindow(CONTROL_WINDOW, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(CONTROL_WINDOW, control_mouse_callback, control_context)
        while True:
            with state_lock:
                system_enabled = state["system_enabled"]
                running_detection = state["running_detection"]
                muted = state["muted"]
                voice_mode_active = state["voice_mode_active"]
                camera_enabled = state["camera_enabled"]
                if state["should_exit"]:
                    break

                while control_context["pending_actions"]:
                    action = control_context["pending_actions"].pop(0)
                    result = execute_control_action(action, state, memory_data, secretary, latest_frame, objects[:])
                    if result:
                        last_control_message = result
                        print(result)
                        if result.startswith("🤖") and not state["muted"]:
                            pass
                    if action == "voice_mode" and state["voice_mode_active"]:
                        threading.Thread(target=voice_loop, daemon=True).start()

            if camera_enabled and cap is None:
                cap = cv2.VideoCapture(0)
                if not cap.isOpened():
                    print("❌ لا يمكن فتح الكاميرا")
                    cap.release()
                    cap = None
                    with state_lock:
                        state["camera_enabled"] = False
                else:
                    cv2.namedWindow("ABDU AI LIFE SYSTEM", cv2.WINDOW_NORMAL)
                    camera_window_open = True
                    print("📷 الكاميرا تعمل الآن")

            if not camera_enabled and cap is not None:
                cap.release()
                cap = None
                if camera_window_open:
                    cv2.destroyWindow("ABDU AI LIFE SYSTEM")
                    camera_window_open = False
                print("📷 تم إغلاق الكاميرا")

            now_ts = time.time()

            if now_ts - last_location_update > LOCATION_REFRESH_SECONDS:
                loc = get_location()
                lat = loc.get("lat", 0)
                lon = loc.get("lon", 0)
                place_name = reverse_place(lat, lon)
                last_location_update = now_ts
                with state_lock:
                    state["location_cache"] = loc
                    state["place_name_cache"] = place_name
                    state["city_cache"] = loc.get("city", "unknown")

            city = loc.get("city", "unknown")
            country = loc.get("country", "unknown")

            frame = None
            if cap is not None:
                ret, frame = cap.read()
                if not ret:
                    print("❌ فشل قراءة إطار الكاميرا")
                    with state_lock:
                        state["camera_enabled"] = False
                        state["running_detection"] = False
                    continue
                latest_frame = frame.copy()
                frame_count += 1

            if (
                frame is not None
                and system_enabled
                and running_detection
                and frame_count % INFERENCE_INTERVAL_FRAMES == 0
            ):
                results = model(frame, verbose=False)[0]
                new_objects = []

                for box in results.boxes:
                    if float(box.conf[0]) < DETECTION_CONFIDENCE:
                        continue
                    cls = int(box.cls[0])
                    name = model.names[cls]
                    new_objects.append(name)

                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(
                        frame,
                        name,
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 255, 0),
                        2,
                    )

                objects = new_objects
                status = scene_status(objects)
                advice = daily_advice(status)
                update_learning(memory_data, city, objects)
                with state_lock:
                    state["status_cache"] = status
                secretary.learn_from_scene(city, objects, status)
                autonomous_decision = secretary.decide(status, objects, city)
                if autonomous_decision:
                    last_control_message = autonomous_decision
                    if not muted:
                        speak_safe(autonomous_decision)

                labels = set(objects)
                new_labels = labels - last_seen_labels
                if new_labels and now_ts - last_auto_capture_time > AUTO_CAPTURE_SECONDS:
                    snap_path = save_snapshot(frame)
                    last_control_message = f"📸 رصد جديد: {', '.join(sorted(new_labels))} | {snap_path}"
                    last_auto_capture_time = now_ts
                last_seen_labels = labels

            voice_summary = f"{city}|{status}|{advice}"
            if (
                system_enabled
                and
                not muted
                and voice_summary != last_voice_summary
                and now_ts - last_speech_time > SPEECH_COOLDOWN_SECONDS
            ):
                speak_safe(f"أنت الآن في {city}. {status}. {advice}")
                last_voice_summary = voice_summary
                last_speech_time = now_ts

            now_time = datetime.now().strftime("%H:%M:%S")
            detections_count = len(objects)
            frames_counter += 1
            if now_ts - last_fps_ts >= 1.0:
                fps = frames_counter / (now_ts - last_fps_ts)
                frames_counter = 0
                last_fps_ts = now_ts

            if frame is not None:
                cv2.rectangle(frame, (0, 0), (1280, 170), (0, 0, 0), -1)
                cv2.putText(frame, "ABDU AI LIFE SYSTEM", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
                cv2.putText(frame, f"Time: {now_time}", (10, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)
                cv2.putText(frame, f"Location: {city} - {country}", (10, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 1)
                cv2.putText(frame, f"Place: {place_name[:70]}", (10, 106), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 255, 180), 1)
                cv2.putText(frame, f"Status: {status}", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                cv2.putText(frame, f"Advice: {advice}", (10, 154), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 1)
                cv2.putText(frame, f"Objects: {detections_count}", (1000, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.putText(frame, f"FPS: {fps:.1f}", (1000, 54), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 255, 200), 2)
                cv2.putText(
                    frame,
                    (
                        f"System:{'ON' if system_enabled else 'STANDBY'}  "
                        f"Camera:{'ON' if camera_enabled else 'OFF'}  "
                        f"Detection:{'ON' if running_detection else 'PAUSED'}  "
                        f"Voice:{'MUTED' if muted else 'ON'}  "
                        f"VoiceMode:{'ON' if voice_mode_active else 'OFF'}"
                    ),
                    (200, 84),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 200, 0),
                    1,
                )
                if show_help_overlay:
                    cv2.rectangle(frame, (15, 185), (470, 380), (0, 0, 0), -1)
                    help_lines = [
                        "Quick Help (H to hide)",
                        "q: Exit",
                        "s: Save memory",
                        "p: Toggle detection",
                        "m: Mute / Unmute",
                        "v: One voice command/chat",
                        "x: Continuous voice mode",
                        "t: Text chat",
                        "c: Capture snapshot",
                        "r: Start/Stop system",
                        "h: Show / hide this help",
                    ]
                    for idx, line in enumerate(help_lines):
                        color = (255, 255, 255) if idx == 0 else (180, 255, 180)
                        cv2.putText(
                            frame,
                            line,
                            (25, 210 + (idx * 17)),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            color,
                            1,
                        )

                cv2.imshow("ABDU AI LIFE SYSTEM", frame)
            panel_img, regions = draw_control_panel(state, last_control_message)
            control_context["regions"] = regions
            cv2.imshow(CONTROL_WINDOW, panel_img)
            if cap is not None and cv2.getWindowProperty("ABDU AI LIFE SYSTEM", cv2.WND_PROP_VISIBLE) < 1:
                print("🪟 تم إغلاق نافذة الكاميرا يدويًا")
                with state_lock:
                    state["camera_enabled"] = False
                    state["running_detection"] = False
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break
            if key == ord("r"):
                with state_lock:
                    state["system_enabled"] = not state["system_enabled"]
                    system_enabled = state["system_enabled"]
                print("🕹️ حالة النظام:", "تشغيل" if system_enabled else "انتظار")
            if key == ord("s"):
                save(memory_data)
                print("💾 تم حفظ الذاكرة")
                if not muted:
                    speak("تم حفظ الذاكرة")
            if key == ord("p"):
                with state_lock:
                    state["running_detection"] = not state["running_detection"]
                    running_detection = state["running_detection"]
                print("⏯️ تم تغيير حالة الرؤية:", "تشغيل" if running_detection else "إيقاف")
            if key == ord("m"):
                with state_lock:
                    state["muted"] = not state["muted"]
                    muted = state["muted"]
                print("🔇 الصوت:", "مكتوم" if muted else "مفعل")
            if key == ord("t"):
                print("⌨️ تم تفعيل المحادثة الكتابية (اكتب في الطرفية ثم Enter)")
                ask_text_chat(memory_data, secretary, objects, city=city, status=status)
            if key == ord("v"):
                heard = listen(timeout=4, phrase_time_limit=7)
                if heard:
                    with state_lock:
                        command_reply = handle_voice_command(heard, state, memory_data, latest_frame)
                        if command_reply:
                            print(f"🤖 {command_reply}")
                            if not state["muted"]:
                                speak_safe(command_reply)
                        else:
                            ai_reply = smart_chat_reply(
                                heard,
                                memory_data,
                                secretary,
                                seen_objects=objects,
                                city=city,
                                status=status,
                            )
                            self_learn(memory_data, secretary, heard, ai_reply)
                            print(f"🤖 {ai_reply}")
                            if not state["muted"]:
                                speak_safe(ai_reply)
            if key == ord("x"):
                with state_lock:
                    state["voice_mode_active"] = not state["voice_mode_active"]
                    current_voice_mode = state["voice_mode_active"]
                print("🎙️ الوضع الصوتي المستمر:", "تشغيل" if current_voice_mode else "إيقاف")
                if current_voice_mode:
                    threading.Thread(target=voice_loop, daemon=True).start()
            if key == ord("c"):
                snap_path = save_snapshot(latest_frame)
                print(f"📸 تم حفظ الصورة: {snap_path}")
            if key == ord("h"):
                show_help_overlay = not show_help_overlay
                print("📘 دليل الشاشة:", "ظاهر" if show_help_overlay else "مخفي")
    finally:
        with state_lock:
            state["voice_mode_active"] = False
        save(memory_data)
        if cap is not None:
            cap.release()
        cv2.destroyAllWindows()
        print("👋 تم إغلاق النظام وحفظ الذاكرة")


if __name__ == "__main__":
    main()
