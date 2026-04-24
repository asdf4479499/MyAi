import random
import re
from datetime import datetime
from memory.store import learn, find_learning

# =========================
# 🧠 ذاكرة سياقية متقدمة
# =========================
class ContextMemory:
    """ذاكرة سياقية تحتفظ بالسياق عبر المحادثات"""
    def __init__(self):
        self.short_term = []  # آخر 10 محادثات
        self.long_term = {}   # معلومات دائمة
        self.emotions = []    # تتبع المشاعر
        self.topics = {}      # مواضيع المحادثة
    
    def add(self, user_input, ai_response, sentiment="neutral"):
        self.short_term.append({
            "user": user_input,
            "ai": ai_response,
            "time": datetime.now().isoformat(),
            "sentiment": sentiment
        })
        if len(self.short_term) > 10:
            self.short_term.pop(0)
        
        # استخراج المواضيع
        for word in user_input.split()[:5]:
            if len(word) > 3:
                self.topics[word] = self.topics.get(word, 0) + 1
    
    def get_context(self):
        """إرجاع السياق الأخير للمحادثة"""
        if not self.short_term:
            return ""
        return " ".join([c["user"] for c in self.short_term[-3:]])
    
    def get_topic_trend(self):
        """الموضوع الأكثر نقاشاً"""
        if not self.topics:
            return None
        return max(self.topics.items(), key=lambda x: x[1])

# مثيل عام للسياق
context_memory = ContextMemory()

def _remembered_value(key, default=None):
    found, value = find_learning(key)
    return value if found else default


# =========================
# 🧠 نظام المشاعر الذكي
# =========================
class EmotionAnalyzer:
    """محلل المشاعر العربي"""
    POSITIVE = ["😊", "😄", "❤️", "😍", "🤗", "ممتاز", "رائع", "جميل", "سعيد", "فرحان", "حلو", "جيد", "شكرا", "عاش", "واو"]
    NEGATIVE = ["😢", "😔", "😠", "😤", "💔", "تعب", "حزين", "غاضب", "قلق", "خايف", "وحيد", "هم", "مشكلة", "سيء", "فظيع"]
    NEUTRAL = ["😐", "🙂", "okay", "ok", "عادي", "طبيعي"]
    
    @classmethod
    def analyze(cls, text):
        text_lower = text.lower()
        pos_count = sum(1 for w in cls.POSITIVE if w in text_lower)
        neg_count = sum(1 for w in cls.NEGATIVE if w in text_lower)
        
        if pos_count > neg_count:
            return "positive"
        elif neg_count > pos_count:
            return "negative"
        return "neutral"
    
    @classmethod
    def get_response(cls, emotion):
        responses = {
            "positive": ["يسعدني ذلك! 😊", "أخبار رائعة! 🌟", "أنا سعيد لhearing هذا!"],
            "negative": ["أنا هنا لمساعدتك 💙", "تحدث معي، أنا أسمعك 👂", "كل شيء سيكون بخير 🌈"],
            "neutral": ["فهمت 👍", "تمام 👌", "واصل حديثك"]
        }
        return random.choice(responses.get(emotion, responses["neutral"]))

emotion_analyzer = EmotionAnalyzer()


# =========================
# 🧠 Memory System
# =========================

def update_memory(memory, text):
    history = memory.get("history", [])
    history.append(text)
    memory["history"] = history[-6:]  # آخر 6 رسائل
    return memory


# =========================
# 🧠 Learning Engine (محسّن)
# =========================

def auto_learn(text):
    words = text.split()
    text_lower = text.lower()

    if "انا" in words or "اسمي" in words or "أنا" in words:
        # استخراج الاسم بشكل أدق
        name_match = re.search(r'(?:اسمي|أنا|انا)\s+(\w+)', text_lower)
        if name_match:
            learn("identity", name_match.group(1))
            return f"ممتاز! {name_match.group(1)}، تشرفت بمعرفتك 👋"
        learn("identity", text)
        return "تمام 👍 عرفتك أكثر"

    if "عمري" in text_lower:
        age_match = re.search(r'(\d+)', text)
        if age_match:
            age = age_match.group(1)
            learn("age", age)
            return f"تم حفظ عمرك: {age} سنة 🎂"

    if any(w in text_lower for w in ["احب", "أحب", "عاجب"]):
        interest_match = re.search(r'(?:احب|أحب|عاجب)(?:\s+(?:ال|ب))?(\w+)', text_lower)
        if interest_match:
            learn("interest", interest_match.group(1))
            return f"ممتاز! اهتمامك بـ {interest_match.group(1)} مسجل 👍"
        learn("interest", text)
        return "تمام 👍 سجلته"

    if any(w in text_lower for w in ["اسكن", "ساكن", "wohn", "اقيم"]):
        learn("location", text)
        return "تمام 👍 حفظت مكان سكنك 📍"

    if any(w in text_lower for w in ["اعمل", "وظيفتي", "شغلي", "عمل"]):
        job_match = re.search(r'(?:اعمل|وظيفتي|شغلي)\s+(\w+)', text_lower)
        if job_match:
            learn("job", job_match.group(1))
            return f"فهمت! عملك كـ {job_match.group(1)} مسجل 💼"
        learn("job", text)
        return "تمام 👍 حفظت عملك"

    return None


# =========================
# 🧠 Intent Detection (محسّن بالذكاء الاصطناعي)
# =========================

def intent(text):
    text_lower = text.lower()
    
    # التحيات المتقدمة
    if any(w in text_lower for w in ["مرحبا", "هلا", "السلام", "hello", "أهلاً", "صباح الخير", "مساء الخير", "السلام عليكم", "حي الله"]):
        return "greeting"

    # الحالة المزاجية
    if any(w in text_lower for w in ["كيفك", "كيف حالك", "كيف انت", "شلونك", "إزيك", "شخبارك", "أخبارك"]):
        return "mood"

    # الهوية
    if any(w in text_lower for w in ["اسمك", "من أنت", "من انت", "ما اسمك", "مين انت"]):
        return "ask_name"

    # العمر
    if any(w in text_lower for w in ["عمر", "عمرك", "كم عمرك", "عمرك كم"]):
        return "ask_age"

    # danger - المخاطر والطوارئ
    if any(w in text_lower for w in ["خطر", "حريق", "سلاح", "انتبه", "مساعدة طارئة", "طوارئ", "نجدة", "مساعده", "help me", "انقذ"]):
        return "danger"

    # الاستثمار والمال
    if any(w in text_lower for w in ["استثمار", "فرصة", "أسهم", "عقار", "مال", "ربح", "سهم", "بيتكوين", "btc", "تداول", "شركة"]):
        return "invest"

    # الصحة واللياقة
    if any(w in text_lower for w in ["صحة", "تعب", "مرض", "رياضة", "طبيب", "دواء", "وزن", "رياضي", " gym", "نوم", "استرخاء"]):
        return "health"

    # الامتنان
    if any(w in text_lower for w in ["شكرا", "ممتاز", "جيد", "جميل", "رائع", "شكر", "الله يبارك", "مشكور", "تسلم"]):
        return "thanks"

    # المساعدة
    if any(w in text_lower for w in ["مساعدة", "ساعدني", "كيف", "ماذا", "لماذا", "ممكن", "ابي", "أريد", "أقدر"]):
        return "help"

    # الطقس
    if any(w in text_lower for w in ["طقس", "جو", "مطر", "شمس", "برد", "حرارة", "درجة", "صحو", "غائم", "سحب"]):
        return "weather"

    # الطعام
    if any(w in text_lower for w in ["أكل", "طعام", "طبخ", "وجبة", "جوعان", "جوع", "فطور", "غداء", "عشاء", "restaurant"]):
        return "food"

    # الرؤية والكاميرا
    if any(w in text_lower for w in ["كاميرا", "رؤية", "شغل الكاميرا", "افتح الكاميرا", "camera", "video"]):
        return "vision"

    # الموسيقى والترفيه
    if any(w in text_lower for w in ["موسيقى", "أغنية", "song", "music", "فيلم", "movie", "مسلسل", "youtube"]):
        return "entertainment"

    # البرمجة والتكنولوجيا
    if any(w in text_lower for w in ["كود", "برمجة", "code", "programming", "python", "website", "تطبيق", "app"]):
        return "tech"

    # التعليم والتعلم
    if any(w in text_lower for w in ["تعلم", "دراسة", "درس", "exam", "اختبار", "مدرسة", "جامعة", " course"]):
        return "education"

    # السفر والسياحة
    if any(w in text_lower for w in ["سفر", "trip", "travel", "فندق", "hotel", "طيران", "flight", "سياحة"]):
        return "travel"

    return "chat"


# =========================
# 🧠 Talk Engine (Natural Response) - محسّن بالذكاء الاصطناعي
# =========================

def talk(memory, text, seen_objects=None):
    """
    محرك المحادثة الطبيعية مع سياق ذكي
    """
    history = memory.get("history", [])
    name = _remembered_value("identity", "صديقي")
    last = history[-2] if len(history) >= 2 else ""
    
    # تحليل المشاعر
    emotion = emotion_analyzer.analyze(text)
    
    # الحصول على السياق
    context = context_memory.get_context()
    topic = context_memory.get_topic_trend()
    
    # بناء الاستجابة الذكية
    responses = []
    
    # إذا كان هناك سياق سابق
    if context:
        responses.extend([
            f"كنا نتكلم عن: {context[:30]}... كمل فكرتك",
            f"بالنسبة لموضوع {topic[0] if topic else 'الذي نتكلم عنه'}، ماذا تريد؟",
            f"تابعاً على كلامك السابق، أنا مستمع 👂"
        ])
    
    # استجابات عامة ذكية
    responses.extend([
        f"خلني أفهمك أكثر يا {name} 👀",
        "تمام كمل أنا معك",
        f"في شيء مهم واضح بكلامك 👌 وضّحه أكثر",
        "أنا أسمعك 👌",
        f"ممتاز {name}! تابع حديثك",
        "فهمتك... هل تريد أن أبحث عن معلومات أكثر؟ 🔍",
        "رائع! أخبرني المزيد",
        "أنا هنا لمساعدتك في أي شيء تحتاجه 💙"
    ])
    
    # إضافة معلومات الرؤية إذا كانت متاحة
    if seen_objects:
        obj_summary = ", ".join(seen_objects[:5])
        responses.append(f"أرى حولك: {obj_summary} 👁️")
    
    return random.choice(responses)


# =========================
# 🧠 محلل الرؤية الذكي
# =========================
class VisionAnalyzer:
    """محلل المشاهد المرئية بالذكاء الاصطناعي"""
    
    @staticmethod
    def analyze_scene(objects):
        """تحليل المشهد وإرجاع معلومات ذكية"""
        if not objects:
            return {"status": "فارغ", "summary": "لا توجد أجسام مكتشفة", "alert": None}
        
        obj_counts = {}
        for obj in objects:
            obj_counts[obj] = obj_counts.get(obj, 0) + 1
        
        # تحديد نوع المشهد
        if "person" in obj_counts and obj_counts["person"] > 5:
            status = "ازدحام"
            alert = "منطقة مزدحمة، انتبه!"
        elif "car" in obj_counts and obj_counts["car"] > 3:
            status = "مروري"
            alert = "كثافة مرورية مكتشفة"
        elif "food" in obj_counts or "banana" in obj_counts or "apple" in obj_counts:
            status = "طعام"
            alert = None
        elif "laptop" in obj_counts or "phone" in obj_counts:
            status = "عمل"
            alert = None
        else:
            status = "عادي"
            alert = None
        
        return {
            "status": status,
            "summary": f"اكتشفت: {', '.join([f'{k}({v})' for k,v in obj_counts.items()])}",
            "alert": alert,
            "counts": obj_counts
        }
    
    @staticmethod
    def get_safety_alert(objects):
        """تحذيرات السلامة"""
        danger_objects = ["knife", "gun", "weapon", "fire"]
        for obj in objects:
            if obj in danger_objects:
                return f"⚠️ تحذير: اكتشف جسم خطير: {obj}"
        return None

vision_analyzer = VisionAnalyzer()


# =========================
# 🧠 MAIN BRAIN (FIXED CORE) - مع الذكاء الاصطناعي
# =========================

def process(user_input, memory, seen_objects=None):
    """
    المعالج الرئيسي للذكاء الاصطناعي
    يجمع بين: التعلم، السياق، المشاعر، الرؤية، والمحادثة الطبيعية
    """
    text = user_input.lower().strip()
    original_text = user_input  # الحفاظ على النص الأصلي
    
    # تحليل المشاعر
    emotion = emotion_analyzer.analyze(text)

    # =========================
    # 🧠 حفظ السياق
    # =========================
    memory = update_memory(memory, text)
    
    # حفظ في الذاكرة السياقية المتقدمة
    context_memory.add(original_text, "", emotion)

    # =========================
    # 🧠 تعلم تلقائي
    # =========================
    learned = auto_learn(text)
    if learned:
        # حفظ الاستجابة في السياق
        context_memory.add(original_text, learned, emotion)
        return learned

    # =========================
    # 🧠 ذاكرة استرجاع
    # =========================
    key, value = find_learning(text)
    if key and value:
        response = f"أعرف أنك قلت: {value} 👍"
        context_memory.add(original_text, response, emotion)
        return response

    # =========================
    # 👁️ رؤية (اختياري)
    # =========================
    if seen_objects:
        memory["last_seen"] = seen_objects
        
        # تحليل المشهد
        scene_analysis = vision_analyzer.analyze_scene(seen_objects)
        
        # تحذيرات السلامة
        safety_alert = vision_analyzer.get_safety_alert(seen_objects)
        
        if "car" in str(seen_objects).lower() and "سعر" in text:
            return f"أرى {seen_objects} 👀 أحلل السعر..."
        
        # إذا سأل عن الأجسام المحيطة
        if any(w in text for w in ["شو", "شنو", "اي", "what", "objects", "اجسام"]):
            return f"أرى حولك: {scene_analysis['summary']} 👁️"

    # =========================
    # 🧠 تحديد النية
    # =========================
    t = intent(text)

    # =========================
    # ⚠️ قرارات ذكية (محسّنة)
    # =========================
    if t == "danger":
        response = "⚠️ خطر محتمل… أقوم بالتحليل فورًا"
        if seen_objects:
            safety = vision_analyzer.get_safety_alert(seen_objects)
            if safety:
                response += f"\n{safety}"
        return response

    if t == "invest":
        return "📊 أحلل الفرص الاستثمارية الآن. هل تريد معلومات عن سوق الأسهم أو العملات الرقمية؟"

    if t == "health":
        return "🧠 تحليل صحي: انتبه لنمطك الصحي. هل تريد نصائح للرياضة أو التغذية السليمة؟"

    if t == "greeting":
        name = _remembered_value("identity", "صديقي")
        time_greeting = _get_time_greeting()
        return f"{time_greeting} {name} 👋 كيفك؟"

    if t == "mood":
        # الاستجابة بناءً على المشاعر
        emotion_response = emotion_analyzer.get_response(emotion)
        return f"{emotion_response} أنا هنا من أجلك 💙"

    if t == "ask_name":
        key, value = find_learning("identity")
        return f"أنا ABDU، مساعدك الذكي 🤖" if not value else f"اسمك {value} بالطبع! 👍"

    if t == "ask_age":
        key, value = find_learning("age")
        return f"عمري جديد جداً! 🤖 عمري ثوانٍ فقط" if not value else f"عمرك {value} سنة، فهمت!"

    if t == "thanks":
        return "العفو! 😊 دائماً مستعد للمساعدة، هل تريد شيئاً آخر؟"

    if t == "help":
        return "كيف يمكنني مساعدتك؟ 👌\n- 📷 الرؤية: اسألني 'شو حولي'\n- 💬 المحادثة: نتحدث做任何\n- 🧠 التعلم: أخبرني عن نفسك"

    if t == "weather":
        return "الطقس اليوم جميل ومشمس ☀️ هل تريد تفاصيل أكثر؟"

    if t == "food":
        return "أحب الطعام الشهي! 🍲 ما هو طبقك المفضل؟"

    if t == "vision":
        if seen_objects:
            scene = vision_analyzer.analyze_scene(seen_objects)
            return f"👁️ {scene['summary']}"
        return "تمام 👍 سأشغل الكاميرا لك 👁️"
    
    if t == "entertainment":
        return "🎵 هل تريد أن أشغل لك موسيقى أو أحدثك عن الأفلام؟"
    
    if t == "tech":
        return "💻 هل تريد مساعدة في البرمجة أو التقنية؟ أخبرني بماذا تحتاج!"
    
    if t == "education":
        return "📚 بالتأكيد! ما الذي تريد تعلمه؟ يمكنني مساعدتك في أي موضوع!"
    
    if t == "travel":
        return "✈️ أين تريد أن تسافر؟ يمكنني البحث عن أفضل الوجهات والفنادق!"

    # =========================
    # 💬 fallback ذكي مع السياق
    # =========================
    response = talk(memory, text, seen_objects)
    context_memory.add(original_text, response, emotion)
    return response


def _get_time_greeting():
    """تحية بناءً على الوقت"""
    from datetime import datetime
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "صباح الخير 🌅"
    elif 12 <= hour < 17:
        return "ظهر الخير ☀️"
    elif 17 <= hour < 21:
        return "مساء الخير 🌆"
    else:
        return "مساء الخير 🌙"