import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("⚔️ صانع معارك شخصيات 2D أكشن")

if st.button("أنشئ معركة أكشن 2D الآن 🔥"):
    with st.spinner("جاري تحريك الشخصيات ورندر المعركة..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 5
        FPS = 30
        GROUND_Y = 920

        impacts = (1.2, 2.6, 3.8, 4.4)
        palette = (
            (255, 100, 0),    # برتقالي ناري
            (255, 220, 50),   # أصفر ساطع
            (255, 255, 255),  # أبيض متوهج
            (0, 220, 255),    # أزرق طاقة
        )

        # توليد شرارات الاصطدام بين الشخصيتين
        particles = []
        for imp_time in impacts:
            cx = WIDTH // 2 + random.randint(-60, 60)
            cy = GROUND_Y - 120
            for _ in range(40):
                angle = random.uniform(0, 2 * np.pi)
                speed = random.uniform(350, 1300)
                particles.append({
                    "t0": imp_time,
                    "cx": cx,
                    "cy": cy,
                    "vx": np.cos(angle) * speed,
                    "vy": np.sin(angle) * speed,
                    "size": random.randint(6, 16),
                    "color": random.choice(palette),
                })

        # دالة مساعدة لرسم خط سميك بين نقطتين باستخدام NumPy
        def draw_line(frame, p1, p2, color, thickness=10):
            x1, y1 = int(p1[0]), int(p1[1])
            x2, y2 = int(p2[0]), int(p2[1])
            steps = max(abs(x2 - x1), abs(y2 - y1), 1)
            xs = np.linspace(x1, x2, steps).astype(int)
            ys = np.linspace(y1, y2, steps).astype(int)
            r = thickness // 2
            for x, y in zip(xs, ys):
                if r <= x < WIDTH - r and r <= y < HEIGHT - r:
                    frame[y - r : y + r, x - r : x + r] = color

        # دالة رسم شخصية 2D (Stickman) بوضعية قتالية
        def draw_fighter(frame, cx, cy, color, facing=1, punch=False, kick=False):
            # الرأس (مربع حاد بأسلوب النينجا)
            head_y = cy - 170
            r = 24
            if r <= cx < WIDTH - r and r <= head_y < HEIGHT - r:
                frame[head_y - r : head_y + r, cx - r : cx + r] = color
                # وشاح متطاير خلف الرأس
                draw_line(frame, (cx, head_y - 10), (cx - 55 * facing, head_y - 25 + int(10 * np.sin(cx * 0.1))), (255, 50, 50), 8)

            # الجذع
            neck = (cx, cy - 145)
            hip = (cx - 10 * facing, cy - 75)
            draw_line(frame, neck, hip, color, 12)

            # الأذرع (وضعية لكمة أو دفاع)
            shoulder = (cx, cy - 135)
            if punch:
                draw_line(frame, shoulder, (cx + 95 * facing, cy - 135), color, 11)
                draw_line(frame, shoulder, (cx - 35 * facing, cy - 110), color, 10)
            else:
                draw_line(frame, shoulder, (cx + 45 * facing, cy - 115), color, 10)
                draw_line(frame, shoulder, (cx + 25 * facing, cy - 150), color, 10)

            # الأرجل (وضعية ركلة أو قفز/ثبات)
            if kick:
                draw_line(frame, hip, (cx + 100 * facing, cy - 95), color, 12)
                draw_line(frame, hip, (cx - 30 * facing, cy), color, 12)
            else:
                draw_line(frame, hip, (cx + 45 * facing, cy), color, 12)
                draw_line(frame, hip, (cx - 45 * facing, cy), color, 12)

        def make_frame(t):
            flash = 0.0
            shake_x, shake_y = 0, 0
            is_clashing = False

            for imp in impacts:
                dt = t - imp
                if 0 <= dt < 0.35:
                    intensity = (1 - dt / 0.35) ** 2
                    flash = max(flash, intensity)
                    shake_x += int(random.uniform(-30, 30) * intensity)
                    shake_y += int(random.uniform(-30, 30) * intensity)
                if -0.15 <= dt <= 0.2:
                    is_clashing = True

            # خلفية داكنة تتوهج عند الاشتباك
            bg = (min(255, int(15 + 150 * flash)), min(255, int(15 + 40 * flash)), min(255, int(25 + 60 * flash)))
            frame = np.full((HEIGHT, WIDTH, 3), bg, dtype=np.uint8)

            # أرضية المعركة
            gy = GROUND_Y + shake_y
            if 0 <= gy < HEIGHT - 10:
                frame[gy : gy + 8, :] = (100, 120, 150)

            # حساب حركة الشخصيتين (اقتراب وارتداد عند الضربات)
            wave_move = abs(np.sin(t * 2.5))
            offset = int(220 * (1 - wave_move)) if not is_clashing else 55

            # البطل الأزرق (يسار)
            p1_x = (WIDTH // 2) - offset + shake_x
            p1_y = GROUND_Y - int(40 * abs(np.sin(t * 5))) + shake_y
            draw_fighter(frame, p1_x, p1_y, color=(0, 200, 255), facing=1, punch=is_clashing, kick=(int(t * 3) % 2 == 0 and is_clashing))

            # الخصم الأحمر (يمين)
            p2_x = (WIDTH // 2) + offset + shake_x
            p2_y = GROUND_Y - int(40 * abs(np.cos(t * 5))) + shake_y
            draw_fighter(frame, p2_x, p2_y, color=(255, 60, 80), facing=-1, punch=(not is_clashing), kick=is_clashing)

            # رسم شرارات الاصطدام
            for p in particles:
                dt = t - p["t0"]
                if 0 <= dt < 0.85:
                    px = int(p["cx"] + p["vx"] * dt + shake_x)
                    py = int(p["cy"] + p["vy"] * dt + 450 * (dt**2) + shake_y)
                    s = max(1, int(p["size"] * (1 - dt / 0.85)))
                    x1, y1 = max(0, px), max(0, py)
                    x2, y2 = min(WIDTH, px + s), min(HEIGHT, py + s)
                    if x1 < x2 and y1 < y2:
                        frame[y1:y2, x1:x2] = p["color"]

            # أشرطة سينمائية
            frame[:110, :] = (0, 0, 0)
            frame[HEIGHT - 110 :, :] = (0, 0, 0)

            return frame

        def make_sound(t):
            pulse = 0.15 * np.sin(2 * np.pi * (60 + 15 * t) * t) * (np.sin(2 * np.pi * 4 * t) > 0)
            boom = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            for imp in impacts:
                dt = t - imp
                mask = (dt >= 0) & (dt < 0.7)
                sub_bass = np.sin(2 * np.pi * 120 * np.exp(-4 * np.maximum(0, dt)) * np.maximum(0, dt))
                blast = 0.5 * noise * np.exp(-6 * np.maximum(0, dt))
                boom += np.where(mask, (0.7 * sub_bass + blast) * np.exp(-3 * np.maximum(0, dt)), 0.0)

            wave = np.clip(pulse + boom, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array((wave, wave))
            return np.column_stack((wave, wave))

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "action_2d_fight.mp4"
        final_video.write_videofile(
            output_file,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )

        st.success("تم إنتاج معركة الشخصيات 2D بنجاح!")
        st.video(output_file)

        with open(output_file, "rb") as file:
            st.download_button(
                label="تحميل معركة 2D (MP4)",
                data=file,
                file_name="action_2d_fight.mp4",
                mime="video/mp4",
            )
