import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("🥋 صانع معارك 2D بحركة سلسة ومتناسقة")

if st.button("أنشئ معركة سلسة الآن ⚡"):
    with st.spinner("جاري حساب المسارات السلسة ورندر المعركة..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 6
        FPS = 30
        GROUND_Y = 920

        # أوقات الضربات المتناغمة (لكمة أزرق، ركلة أحمر، اشتباك، ضربة قاضية)
        impacts = (1.5, 2.7, 3.9, 5.0)
        palette = (
            (255, 110, 20),   # برتقالي ناري
            (255, 225, 60),   # أصفر ساطع
            (255, 255, 255),  # أبيض متوهج
            (0, 210, 255),    # أزرق طاقة
        )

        # دالة تنعيم الحركة (Ease-In-Out) لمنع التغير المفاجئ
        def smoothstep(x):
            x = np.clip(x, 0.0, 1.0)
            return x * x * (3.0 - 2.0 * x)

        # دالة لحساب قوة الضربة بسلاسة (تبدأ من 0، تصل لـ 1 عند وقت الضربة، وتعود لـ 0)
        def get_action_curve(t, hit_time, windup=0.25, recovery=0.25):
            if hit_time - windup <= t <= hit_time:
                return smoothstep((t - (hit_time - windup)) / windup)
            elif hit_time < t <= hit_time + recovery:
                return 1.0 - smoothstep((t - hit_time) / recovery)
            return 0.0

        # توليد شرارات الاصطدام
        particles = []
        for imp_time in impacts:
            cx = WIDTH // 2
            cy = GROUND_Y - 125
            for _ in range(40):
                angle = random.uniform(0, 2 * np.pi)
                speed = random.uniform(300, 1100)
                particles.append({
                    "t0": imp_time,
                    "cx": cx,
                    "cy": cy,
                    "vx": np.cos(angle) * speed,
                    "vy": np.sin(angle) * speed,
                    "size": random.randint(6, 15),
                    "color": random.choice(palette),
                })

        # رسم خط سميك مع أطراف دائرية ناعمة
        def draw_limb(frame, p1, p2, color, thickness=12):
            x1, y1 = int(p1[0]), int(p1[1])
            x2, y2 = int(p2[0]), int(p2[1])
            steps = max(abs(x2 - x1), abs(y2 - y1), 1)
            xs = np.linspace(x1, x2, steps).astype(int)
            ys = np.linspace(y1, y2, steps).astype(int)
            r = thickness // 2
            for x, y in zip(xs, ys):
                if r <= x < WIDTH - r and r <= y < HEIGHT - r:
                    frame[y - r : y + r, x - r : x + r] = color

        # رسم شخصية 2D بمفاصل مرنة (كوع، ركبة، ميلان الجذع)
        def draw_smooth_fighter(frame, cx, cy, color, facing=1, punch_amt=0.0, kick_amt=0.0, lean=0.0, breathe=0.0):
            # ميلان الجسم للأمام عند الهجوم أو للخلف عند تلقي الضربة
            lean_px = int(lean * 25 * facing)
            crouch = int(breathe * 6)

            hip = (cx, cy - 80 + crouch)
            neck = (cx + lean_px, cy - 155 + crouch)
            head_x = cx + int(lean_px * 1.3)
            head_y = cy - 182 + crouch

            # 1. الرأس والوشاح المتماوج بسلاسة
            r = 22
            if r <= head_x < WIDTH - r and r <= head_y < HEIGHT - r:
                frame[head_y - r : head_y + r, head_x - r : head_x + r] = color
                scarf_wave = int(12 * np.sin(breathe * 8))
                draw_limb(frame, (head_x, head_y - 5), (head_x - 50 * facing, head_y - 15 + scarf_wave), (255, 60, 60), 7)

            # 2. الجذع
            draw_limb(frame, neck, hip, color, 13)

            # 3. الذراع الأمامية (تنتقل بسلاسة من وضعية الدفاع إلى اللكمة المستقيمة)
            shoulder = (neck[0], neck[1] + 10)
            guard_hand = (shoulder[0] + 40 * facing, shoulder[1] + 15)
            punch_hand = (shoulder[0] + 105 * facing, shoulder[1] - 5)
            hand_x = guard_hand[0] + (punch_hand[0] - guard_hand[0]) * punch_amt
            hand_y = guard_hand[1] + (punch_hand[1] - guard_hand[1]) * punch_amt
            draw_limb(frame, shoulder, (hand_x, hand_y), color, 11)

            # الذراع الخلفية (تتوازن مع الحركة)
            back_hand = (shoulder[0] - int(25 * facing * (1 + punch_amt)), shoulder[1] + 25)
            draw_limb(frame, shoulder, back_hand, color, 10)

            # 4. الساق الخلفية (ثابتة على الأرض)
            back_foot = (cx - 40 * facing, cy)
            draw_limb(frame, hip, back_foot, color, 12)

            # 5. الساق الأمامية (تنتقل بسلاسة من الوقوف إلى الركلة العالية)
            stand_foot = (cx + 40 * facing, cy)
            kick_foot = (cx + 110 * facing, cy - 115)
            foot_x = stand_foot[0] + (kick_foot[0] - stand_foot[0]) * kick_amt
            foot_y = stand_foot[1] + (kick_foot[1] - stand_foot[1]) * kick_amt
            draw_limb(frame, hip, (foot_x, foot_y), color, 12)

        def make_frame(t):
            flash = 0.0
            shake_x, shake_y = 0, 0

            for imp in impacts:
                dt = t - imp
                if 0 <= dt < 0.3:
                    intensity = (1 - dt / 0.3) ** 2
                    flash = max(flash, intensity)
                    shake_x += int(random.uniform(-22, 22) * intensity)
                    shake_y += int(random.uniform(-22, 22) * intensity)

            bg = (min(255, int(18 + 130 * flash)), min(255, int(20 + 35 * flash)), min(255, int(30 + 50 * flash)))
            frame = np.full((HEIGHT, WIDTH, 3), bg, dtype=np.uint8)

            # أرضية الساحة
            gy = GROUND_Y + shake_y
            if 0 <= gy < HEIGHT - 10:
                frame[gy : gy + 6, :] = (90, 110, 140)

            # حساب منحنيات الهجوم لكل ضربة بسلاسة
            hit1 = get_action_curve(t, 1.5)  # لكمة البطل الأزرق
            hit2 = get_action_curve(t, 2.7)  # ركلة الخصم الأحمر
            hit3 = get_action_curve(t, 3.9)  # اشتباك مزدوج
            hit4 = get_action_curve(t, 5.0, windup=0.3, recovery=0.5)  # الضربة القاضية

            # حساب المسافة بين المقاتلين بسلاسة (اقتراب تدريجي ثم ارتداد ناعم)
            base_dist = 180
            if t < 1.0:
                # دخول تدريجي للساحة في البداية
                dist = 300 - 120 * smoothstep(t / 1.0)
            else:
                # تقارب عند الضربات وارتداد بعدها
                clash_pull = max(hit1, hit2, hit3, hit4)
                dist = base_dist - 115 * clash_pull

            # ارتداد الخصم الأحمر للخلف في نهاية المشهد بعد الضربة القاضية
            knockback = 180 * smoothstep((t - 5.0) / 0.7) if t > 5.0 else 0

            # البطل الأزرق (يسار)
            p1_x = int((WIDTH // 2) - dist + shake_x)
            p1_y = GROUND_Y - int(45 * hit4) + shake_y  # يقفز قليلاً في الضربة القاضية
            draw_smooth_fighter(
                frame, p1_x, p1_y,
                color=(0, 200, 255),
                facing=1,
                punch_amt=max(hit1, hit3),
                kick_amt=hit4,
                lean=max(hit1, hit3, hit4) - 0.5 * hit2,
                breathe=np.sin(t * 4)
            )

            # الخصم الأحمر (يمين)
            p2_x = int((WIDTH // 2) + dist + knockback + shake_x)
            p2_y = GROUND_Y + shake_y
            draw_smooth_fighter(
                frame, p2_x, p2_y,
                color=(255, 65, 85),
                facing=-1,
                punch_amt=hit3,
                kick_amt=hit2,
                lean=max(hit2, hit3) - 0.8 * max(hit1, hit4),
                breathe=np.cos(t * 4)
            )

            # شرارات الاصطدام
            for p in particles:
                dt = t - p["t0"]
                if 0 <= dt < 0.8:
                    px = int(p["cx"] + p["vx"] * dt + shake_x)
                    py = int(p["cy"] + p["vy"] * dt + 450 * (dt**2) + shake_y)
                    s = max(1, int(p["size"] * (1 - dt / 0.8)))
                    x1, y1 = max(0, px), max(0, py)
                    x2, y2 = min(WIDTH, px + s), min(HEIGHT, py + s)
                    if x1 < x2 and y1 < y2:
                        frame[y1:y2, x1:x2] = p["color"]

            # أشرطة سينمائية
            frame[:110, :] = (0, 0, 0)
            frame[HEIGHT - 110 :, :] = (0, 0, 0)

            return frame

        def make_sound(t):
            pulse = 0.14 * np.sin(2 * np.pi * (58 + 12 * t) * t) * (np.sin(2 * np.pi * 4 * t) > 0)
            boom = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            for imp in impacts:
                dt = t - imp
                mask = (dt >= 0) & (dt < 0.65)
                sub_bass = np.sin(2 * np.pi * 115 * np.exp(-4 * np.maximum(0, dt)) * np.maximum(0, dt))
                blast = 0.45 * noise * np.exp(-6 * np.maximum(0, dt))
                boom += np.where(mask, (0.7 * sub_bass + blast) * np.exp(-3 * np.maximum(0, dt)), 0.0)

            wave = np.clip(pulse + boom, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array((wave, wave))
            return np.column_stack((wave, wave))

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "smooth_action_2d.mp4"
        final_video.write_videofile(
            output_file,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )

        st.success("تم إنتاج المعركة السلسة بنجاح!")
        st.video(output_file)

        with open(output_file, "rb") as file:
            st.download_button(
                label="تحميل الفيديو (MP4)",
                data=file,
                file_name="smooth_action_2d.mp4",
                mime="video/mp4",
            )

