import cv2

"""
=========================================================
👁️ Vision Module - الكاميرا
=========================================================

💡 هذا الملف مسؤول عن تشغيل الكاميرا فقط
لاحقًا نضيف:
- YOLO detection
- object recognition
=========================================================
"""


def open_camera():
    """
    📷 تشغيل الكاميرا وعرض الفيديو
    """

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ لا يمكن فتح الكاميرا")
        return

    print("👁️ الكاميرا تعمل... اضغط Q أو ESC للخروج")

    while True:

        ret, frame = cap.read()

        if not ret:
            print("❌ خطأ في قراءة الكاميرا")
            break

        cv2.imshow("OMNI AI Vision", frame)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'), 27):
            break

        # إذا أغلق المستخدم النافذة يدوياً
        if cv2.getWindowProperty("OMNI AI Vision", cv2.WND_PROP_VISIBLE) < 1:
            break

    cap.release()
    cv2.destroyAllWindows()