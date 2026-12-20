import random
import numpy as np
import streamlit as st
from moviepy import AudioClip, VideoClip

st.title("🎬 صانع الفيديو العشوائي")

if st.button("أنشئ فيديو عشوائي الآن"):
    with st.spinner("جاري توليد الفيديو... يرجى الانتظار بضع ثوانٍ"):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 5
        FPS = 24

        # 1. إعداد لون الخلفية وبيانات المربعات العشوائية
        bg_color = np.array(
            [
                random.randint(20, 100),
                random.randint(20, 100),
                random.randint(50, 150),
            ],
            dtype=np.uint8,
        )

        boxes = []
        for _ in range(15):
            boxes.append({
                "size": random.randint(40, 120),
                "color": np.array(
                    [
                        random.randint(100, 255),
                        random.randint(100, 255),
                        random.randint(100, 255),
                    ],
                    dtype=np.uint8,
                ),
                "sx": random.randint(0, WIDTH - 120),
                "sy": random.randint(0, HEIGHT - 120),
                "vx": random.randint(-200, 200),
                "vy": random.randint(-200, 200),
            })

        # 2. دالة رسم كل إطار مباشرة باستخدام NumPy (سريعة وبدون أخطاء أبعاد)
        def make_frame(t):
            frame = np.full((HEIGHT, WIDTH, 3), bg_color, dtype=np.uint8)
            for b in boxes:
                x1 = int(b["sx"] + b["vx"] * t)
                y1 = int(b["sy"] + b["vy"] * t)
                x2 = x1 + b["size"]
                y2 = y1 + b["size"]

                # قص الإحداثيات لتبقى دائماً داخل حدود الشاشة
                cx1, cy1 = max(0, x1), max(0, y1)
                cx2, cy2 = min(WIDTH, x2), min(HEIGHT, y2)

                if cx1 < cx2 and cy1 < cy2:
                    frame[cy1:cy2, cx1:cx2] = b["color"]
            return frame

        # 3. توليد صوت ستيريو عشوائي متوافق مع MoviePy 2.0
        freq = random.randint(220, 660)

        def make_sound(t):
            wave = 0.3 * np.sin(
                2 * np.pi * freq * t * (1 + 0.5 * np.sin(2 * np.pi * 2 * t))
            )
            if np.ndim(t) == 0:
                return np.array([wave, wave])
            return np.column_stack([wave, wave])

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "random_result.mp4"
        final_video.write_videofile(
            output_file,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )

        st.success("تم إنشاء الفيديو بنجاح!")
        st.video(output_file)

        with open(output_file, "rb") as file:
            st.download_button(
                label="تحميل الفيديو (MP4)",
                data=file,
                file_name="random_video.mp4",
                mime="video/mp4",
            )
