"""
=========================================================
💾 Memory Module - ذاكرة + تعلم ذاتي (نسخة مطوّرة بالذكاء الاصطناعي)
=========================================================

💡 هذا الإصدار:
- حفظ/تحميل البيانات (كما هو)
- تعلم كلمات ومعاني جديدة
- البحث داخل التعلم بمرونة
- حماية من الأخطاء
- ذاكرة سياقية متقدمة
- تحليل المشاعر والسياق

=========================================================
"""

import os
import json
from datetime import datetime
from collections import deque

# =========================
# 📁 الملفات
# =========================

MEMORY_FILE = "memory.json"
LEARNING_FILE = "learning.json"
CONTEXT_FILE = "context.json"

# =========================
# 🧠 ذاكرة سياق متقدمة
# =========================
class ContextAwareMemory:
    """ذاكرة تعمل بالذكاء الاصطناعي تحتفظ بالسياق"""
    
    def __init__(self, max_history=50):
        self.max_history = max_history
        self.short_term = deque(maxlen=20)  # ذاكرة قصيرة المدى
        self.long_term = {}  # ذاكرة طويلة المدى
        self.keywords = {}   # كلمات مفتاحية
        self.sentiments = [] # تحليل المشاعر
    
    def add_interaction(self, user_input, ai_response, sentiment="neutral"):
        """إضافة تفاعل جديد"""
        interaction = {
            "user": user_input,
            "ai": ai_response,
            "timestamp": datetime.now().isoformat(),
            "sentiment": sentiment
        }
        self.short_term.append(interaction)
        
        # استخراج الكلمات المفتاحية
        for word in user_input.split():
            if len(word) > 3:
                self.keywords[word] = self.keywords.get(word, 0) + 1
        
        # تتبع المشاعر
        self.sentiments.append(sentiment)
        if len(self.sentiments) > 10:
            self.sentiments.pop(0)
    
    def get_recent_context(self, n=3):
        """الحصول على آخر n تفاعلات"""
        return list(self.short_term)[-n:] if self.short_term else []
    
    def get_trending_topics(self, n=5):
        """المواضيع الأكثر شيوعاً"""
        sorted_topics = sorted(self.keywords.items(), key=lambda x: x[1], reverse=True)
        return [topic for topic, _ in sorted_topics[:n]]
    
    def get_sentiment_trend(self):
        """اتجاه المشاعر"""
        if not self.sentiments:
            return "neutral"
        positive = self.sentiments.count("positive")
        negative = self.sentiments.count("negative")
        if positive > negative:
            return "positive"
        elif negative > positive:
            return "negative"
        return "neutral"
    
    def to_dict(self):
        return {
            "short_term": list(self.short_term),
            "long_term": self.long_term,
            "keywords": self.keywords,
            "sentiments": self.sentiments
        }
    
    @classmethod
    def from_dict(cls, data):
        instance = cls()
        instance.short_term = deque(data.get("short_term", []), maxlen=20)
        instance.long_term = data.get("long_term", {})
        instance.keywords = data.get("keywords", {})
        instance.sentiments = data.get("sentiments", [])
        return instance


# مثيل عام للسياق
context_memory = ContextAwareMemory()


def _load_json(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        return {}


def _save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)
        return True
    except OSError:
        return False


# =========================
# 💾 الذاكرة الأساسية
# =========================

def load():
    """تحميل الذاكرة مع السياق"""
    memory = _load_json(MEMORY_FILE)
    
    # تحميل السياق إذا وُجد
    global context_memory
    context_data = _load_json(CONTEXT_FILE)
    if context_data:
        context_memory = ContextAwareMemory.from_dict(context_data)
    
    return memory


def save(data):
    """حفظ الذاكرة مع السياق"""
    _save_json(MEMORY_FILE, data)
    
    # حفظ السياق
    global context_memory
    _save_json(CONTEXT_FILE, context_memory.to_dict())


# =========================
# 🧠 التعلم الذاتي (محسّن)
# =========================

def learn(key, value, metadata=None):
    """
    🧠 حفظ معلومة جديدة مع بيانات وصفية
    """
    data = get_learned()

    key = key.strip().lower()
    value = value.strip()

    # حفظ مع البيانات الوصفية
    if metadata:
        data[key] = {
            "value": value,
            "learned_at": datetime.now().isoformat(),
            "metadata": metadata
        }
    else:
        data[key] = {
            "value": value,
            "learned_at": datetime.now().isoformat()
        }

    _save_json(LEARNING_FILE, data)
    
    # تحديث الذاكرة السياقية
    global context_memory
    context_memory.long_term[key] = value


def get_learned():
    """
    🧠 تحميل كل ما تعلمه
    """
    return _load_json(LEARNING_FILE)


def find_learning(text):
    """
    🧠 البحث الذكي داخل التعلم
    """
    data = get_learned()
    text = text.lower()

    for key, value in data.items():
        # التعامل مع القاموس أو القيمة المباشرة
        if isinstance(value, dict):
            stored_value = value.get("value", "")
        else:
            stored_value = value
            
        if key in text:
            return key, stored_value

    return None, None


# =========================
# 🧠 دوال مساعدة للذكاء الاصطناعي
# =========================

def get_context_summary():
    """ملخص السياق الحالي"""
    global context_memory
    return {
        "recent": context_memory.get_recent_context(3),
        "trending": context_memory.get_trending_topics(5),
        "sentiment": context_memory.get_sentiment_trend()
    }


def clear_old_memory(days=30):
    """مسح الذاكرة القديمة"""
    data = get_learned()
    from datetime import timedelta
    
    cutoff = datetime.now() - timedelta(days=days)
    cleaned = {}
    
    for key, value in data.items():
        if isinstance(value, dict):
            learned_at = value.get("learned_at", "")
            if learned_at:
                try:
                    learned_date = datetime.fromisoformat(learned_at)
                    if learned_date > cutoff:
                        cleaned[key] = value
                except:
                    cleaned[key] = value
        else:
            cleaned[key] = value
    
    _save_json(LEARNING_FILE, cleaned)
    return f"تم مسح {len(data) - len(cleaned)} عناصر قديمة"