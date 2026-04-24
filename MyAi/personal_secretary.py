from __future__ import annotations

from collections import Counter
from datetime import datetime


class PersonalSecretary:
    """
    Learns from chat and vision, then suggests autonomous decisions.
    """

    def __init__(self, memory_data: dict):
        self.memory_data = memory_data
        self.state = memory_data.setdefault(
            "secretary",
            {
                "chat_count": 0,
                "scene_count": 0,
                "last_decision": "",
                "preferred_topics": {},
                "object_trends": {},
                "decisions": [],
                "daily_notes": [],
            },
        )

    def learn_from_chat(self, user_text: str, ai_reply: str):
        self.state["chat_count"] += 1
        self.state["last_chat"] = {"user": user_text, "assistant": ai_reply}

        for word in user_text.split():
            token = word.strip().lower()
            if len(token) < 3:
                continue
            pref = self.state["preferred_topics"]
            pref[token] = pref.get(token, 0) + 1

    def learn_from_scene(self, city: str, objects: list[str], status: str):
        self.state["scene_count"] += 1
        self.state["last_scene"] = {
            "city": city,
            "status": status,
            "objects": objects[:10],
            "time": datetime.now().strftime("%H:%M:%S"),
        }

        trends = self.state["object_trends"]
        for name, count in Counter(objects).items():
            trends[name] = trends.get(name, 0) + count

    def decide(self, status: str, objects: list[str], city: str) -> str | None:
        if "ازدحام" in status:
            decision = f"اقترح تأجيل الخروج الآن في {city} بسبب الازدحام."
        elif objects.count("person") > 10:
            decision = "اقترح تفعيل وضع التنبيهات العالية للمناطق المزدحمة."
        elif objects.count("car") > 6:
            decision = "اقترح اختيار طريق بديل أقل ازدحاماً."
        elif len(objects) == 0:
            decision = "اقترح استغلال الوقت للتركيز أو إنجاز المهام."
        else:
            decision = None

        if decision:
            self.state["last_decision"] = decision
            self.state["decisions"].append(
                {
                    "decision": decision,
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
            self.state["decisions"] = self.state["decisions"][-40:]
        return decision

    def brief(self) -> str:
        top_topics = sorted(self.state["preferred_topics"].items(), key=lambda x: x[1], reverse=True)[:3]
        top_objects = sorted(self.state["object_trends"].items(), key=lambda x: x[1], reverse=True)[:3]
        topics_text = ", ".join([w for w, _ in top_topics]) if top_topics else "لا يوجد بعد"
        objects_text = ", ".join([w for w, _ in top_objects]) if top_objects else "لا يوجد بعد"
        last_decision = self.state.get("last_decision", "لا يوجد قرار بعد")
        return (
            f"📌 موجز السكرتير:\n"
            f"- محادثات: {self.state.get('chat_count', 0)}\n"
            f"- مشاهد مرصودة: {self.state.get('scene_count', 0)}\n"
            f"- أكثر مواضيعك: {topics_text}\n"
            f"- أكثر أشياء تم رصدها: {objects_text}\n"
            f"- آخر قرار ذاتي: {last_decision}"
        )

    def personal_decision(self, user_text: str, city: str, status: str, learned_profile: dict) -> str:
        profile_name = learned_profile.get("identity", "صديقي")
        profile_job = learned_profile.get("job")
        profile_interest = learned_profile.get("interest")
        text = user_text.lower()

        if "تعب" in text or "مضغوط" in text:
            return f"يا {profile_name} قراري الآن: خذ استراحة قصيرة 10 دقائق ثم ارجع بهدوء."
        if "وش اسوي" in text or "ماذا افعل" in text or "قرار" in text:
            if "ازدحام" in status:
                return f"قراري الشخصي لك: لا تتحرك الآن في {city}، انتظر حتى يخف الزحام."
            if profile_job:
                return f"قراري الشخصي: ركز اليوم على خطوة واحدة مهمة في عملك ({profile_job})."
            return "قراري الشخصي: أنجز مهمة قصيرة الآن ثم راجع التقدم بعد ساعة."
        if profile_interest and ("ملل" in text or "طفشان" in text):
            return f"قراري الشخصي: خذ 20 دقيقة لنشاط تحبه ({profile_interest}) ثم كمل يومك."

        # Baseline evolving suggestion from trends and scene state.
        if "هادئ" in status:
            return "قراري الشخصي: هذا وقت ممتاز للتخطيط أو التعلم الهادئ."
        return "قراري الشخصي: كمل بخطوات صغيرة وثابتة وأنا أتعلم نمطك لأعطيك قرارات أدق."
