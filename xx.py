import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("🔥 صانع فيديوهات الأكشن البرمجي")

if st.button("أنشئ مشهد أكشن الآن 💥"):
    with st.spinner("جاري رندر المؤثرات البصرية والصوتية..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 5
        FPS = 30  # رفع الإطارات لسلاسة حركة الأكشن

        # توقيت الانفجارات الرئيسية في الفيديو (بالثواني)
        impacts = [0.8, 2.2, 3.6, 4.3]

        # توليد شرارات عشوائية لكل انفجار
        particles = []
        for imp_time in impacts:
            cx = random.randint(200, WIDTH - 200)
            cy = random.randint(300, HEIGHT - 300)
            for _ in range(35):
                angle = random.uniform(0, 2 * np.pi)
                speed = random.uniform(300, 1200)
                particles.append({
                    "t0": imp_time,
                    "cx": cx,
                    "cy": cy,
                    "vx": np.cos(angle) * speed,
                    "vy": np.sin(angle) * speed,
                    "size": random.randint(6, 18),
                    "color": random.choice([,  # برتقالي ناري,  # أصفر ساطع,  # أبيض متوهج,  # أحمر قاني
                    ]),
                })

        # خطوط سرعة (Speed Lines) على الأطراف
        speed_lines = [
            {
                "y": random.randint(0, HEIGHT),
                "speed": random.randint(1800, 3500),
                "length": random.randint(150, 400),
                "thickness": random.randint(2, 6),
                "offset": random.uniform(0, 5),
            }
            for _ in range(25)
        ]

        def make_frame(t):
            # 1. خلفية داكنة تتوهج بالأحمر عند لحظات الانفجار
            flash = 0.0
            shake_x, shake_y = 0, 0

            for imp in impacts:
                dt = t - imp
                if 0 <= dt < 0.35:
                    intensity = (1 - dt / 0.35) ** 2
                    flash = max(flash, intensity)
                    # اهتزاز الكاميرا (Camera Shake)
                    shake_x += int(random.uniform(-35, 35) * intensity)
                    shake_y += int(random.uniform(-35, 35) * intensity)

            bg_r = min(255, int(15 + 180 * flash))
            bg_g = min(255, int(10 + 40 * flash))
            bg_b = min(255, int(20 + 30 * flash))
            frame = np.full((HEIGHT, WIDTH, 3), [bg_r, bg_g, bg_b], dtype=np.uint8)

            # 2. رسم خطوط السرعة الأفقية
            for line in speed_lines:
                lx = int(
                    ((t + line["offset"]) * line["speed"]) % (WIDTH + line["length"])
                    - line["length"]
                )
                ly = min(HEIGHT - line["thickness"], max(0, line["y"] + shake_y))
                x1, x2 = max(0, lx), min(WIDTH, lx + line["length"])
                if x1 < x2:
                    frame[ly : ly + line["thickness"], x1:x2] = [180, 220, 255]

            # 3. رسم شرارات الانفجار المتطايرة
            for p in particles:
                dt = t - p["t0"]
                if 0 <= dt < 0.9:
                    px = int(p["cx"] + p["vx"] * dt + shake_x)
                    py = int(
                        p["cy"] + p["vy"] * dt + 400 * (dt**2) + shake_y
                    )  # مع جاذبية
                    s = max(1, int(p["size"] * (1 - dt / 0.9)))
                    x1, y1 = max(0, px), max(0, py)
                    x2, y2 = min(WIDTH, px + s), min(HEIGHT, py + s)
                    if x1 < x2 and y1 < y2:
                        frame[y1:y2, x1:x2] = p["color"]

            # 4. أشرطة سينمائية سوداء في الأعلى والأسفل (Cinematic Letterbox)
            bar_h = 110
            frame[:bar_h, :] = [0, 0, 0]
            frame[HEIGHT - bar_h :, :] = [0, 0, 0]

            return frame

        # 5. توليد صوت أكشن (Bass Drops + صوت انفجارات + نبض متسارع)
        def make_sound(t):
            # نبض إلكتروني متسارع (Tension Pulse)
            pulse = 0.15 * np.sin(2 * np.pi * (55 + 15 * t) * t) * (np.sin(2 * np.pi * 4 * t) > 0)

            # مؤثرات صوتية عند كل انفجار
            boom = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            for imp in impacts:
                dt = t - imp
                mask = (dt >= 0) & (dt < 0.7)
                # هبوط تردد البيس (Sub-bass drop)
                sub_bass = np.sin(2 * np.pi * 110 * np.exp(-4 * np.maximum(0, dt)) * np.maximum(0, dt))
                # صوت الانفجار (Filtered Noise)
                blast = 0.5 * noise * np.exp(-6 * np.maximum(0, dt))
                boom += np.where(mask, (0.7 * sub_bass + blast) * np.exp(-3 * np.maximum(0, dt)), 0.0)

            wave = np.clip(pulse + boom, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array([wave, wave])
            return np.column_stack([wave, wave])

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "action_result.mp4"
        final_video.write_videofile(
            output_file,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )

        st.success("تم إنتاج مشهد الأكشن بنجاح!")
        st.video(output_file)

        with open(output_file, "rb") as file:
            st.download_button(
                label="تحميل فيديو الأكشن (MP4)",
                data=file,
                file_name="action_scene.mp4",
                mime="video/mp4",
            )
