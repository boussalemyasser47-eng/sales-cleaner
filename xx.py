import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("⚡ صانع معارك 2D بمظهر أنمي احترافي")

if st.button("أنشئ المعركة بالمظهر الجديد 🔥"):
    with st.spinner("جاري تصميم الشخصيات والإضاءة ورندر الفيديو..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 7
        FPS = 30
        GROUND_Y = 940

        impacts = (1.5, 2.8, 4.1, 5.5)
        palette = (
            (255, 110, 20),   # برتقالي ناري
            (255, 225, 60),   # أصفر ساطع
            (255, 255, 255),  # أبيض متوهج
            (0, 220, 255),    # أزرق طاقة
        )

        # تجهيز خلفية متدرجة اللون مسبقاً لسرعة الرندر
        y_grad = np.reshape(np.linspace(0, 1, HEIGHT), (HEIGHT, 1, 1))
        BASE_BG = (
            y_grad * np.array((12, 16, 32)) + (1 - y_grad) * np.array((35, 20, 55))
        ).astype(np.uint8)


        def smoothstep(x):
            x = np.clip(x, 0.0, 1.0)
            return x * x * (3.0 - 2.0 * x)

        def get_action_curve(t, hit_time, windup=0.28, recovery=0.28):
            if hit_time - windup <= t <= hit_time:
                return smoothstep((t - (hit_time - windup)) / windup)
            elif hit_time < t <= hit_time + recovery:
                return 1.0 - smoothstep((t - hit_time) / recovery)
            return 0.0

        particles = []
        for idx, imp_time in enumerate(impacts):
            cx = WIDTH // 2
            cy = GROUND_Y - 135
            count = 75 if idx == 3 else 40
            for _ in range(count):
                angle = random.uniform(0, 2 * np.pi)
                speed = random.uniform(350, 1450 if idx == 3 else 1050)
                particles.append({
                    "t0": imp_time,
                    "cx": cx,
                    "cy": cy,
                    "vx": np.cos(angle) * speed,
                    "vy": np.sin(angle) * speed,
                    "size": random.randint(6, 16),
                    "color": random.choice(palette),
                })

        def draw_limb(frame, p1, p2, color, thickness=12):
            x1, y1 = int(p1[0]), int(p1[1])
            x2, y2 = int(p2[0]), int(p2[1])
            steps = max(abs(x2 - x1), abs(y2 - y1), 1)
            xs = np.linspace(x1, x2, steps).astype(int)
            ys = np.linspace(y1, y2, steps).astype(int)
            r = thickness // 2
            for x, y in zip(xs, ys):
                x_min = max(0, x - r)
                x_max = min(WIDTH, x + r)
                y_min = max(0, y - r)
                y_max = min(HEIGHT, y + r)
                if x_min < x_max and y_min < y_max:
                    frame[y_min:y_max, x_min:x_max] = color
        def draw_neon_limb(frame, p1, p2, main_color, glow_color, thickness=12):
            draw_limb(frame, p1, p2, glow_color, thickness + 8)
            draw_limb(frame, p1, p2, main_color, thickness)

        def draw_circle(frame, center, radius, color, filled=True, thickness=4):
            cx, cy = int(center[0]), int(center[1])
            r = int(radius)
            if r <= 0:
                return
            pad = r + thickness
            y_min = max(0, cy - pad)
            y_max = min(HEIGHT, cy + pad + 1)
            x_min = max(0, cx - pad)
            x_max = min(WIDTH, cx + pad + 1)
            if y_min >= y_max or x_min >= x_max:
                return
            ys = np.reshape(np.arange(y_min, y_max), (-1, 1))
            xs = np.reshape(np.arange(x_min, x_max), (1, -1))
            dist_sq = (xs - cx) ** 2 + (ys - cy) ** 2
            if filled:
                mask = dist_sq <= r ** 2
            else:
                inner = max(0, r - thickness // 2) ** 2
                outer = (r + thickness // 2) ** 2
                mask = (dist_sq <= outer) & (dist_sq >= inner)
            sub_frame = frame[y_min:y_max, x_min:x_max]
            if mask.shape == sub_frame.shape[:2]:
                sub_frame[mask] = color


        def draw_pro_fighter(frame, cx, cy, main_color, glow_color, accent_color, facing=1, punch_amt=0.0, kick_amt=0.0, lean=0.0, breathe=0.0):
            # ظل أرضي تحت المقاتل
            shadow_y = GROUND_Y + 6
            if 40 <= cx < WIDTH - 40 and shadow_y < HEIGHT - 6:
                frame[shadow_y - 4 : shadow_y + 4, cx - 45 : cx + 45] = (10, 12, 20)

            walk_phase = cx * 0.08 * facing
            walk_amp = max(0.0, 1.0 - kick_amt * 1.5)
            step_bob = int(abs(np.sin(walk_phase)) * 8 * walk_amp)
            lean_px = int(lean * 30 * facing)
            crouch = int(breathe * 4) - step_bob

            hip = (cx, cy - 88 + crouch)
            chest = (cx + int(lean_px * 0.7), cy - 140 + crouch)
            neck = (cx + lean_px, cy - 170 + crouch)
            head = (cx + int(lean_px * 1.35), cy - 202 + crouch)

            # 1. الرأس وعصابة النينجا المتوهجة
            draw_circle(frame, head, 28, glow_color, filled=True)
            draw_circle(frame, head, 22, main_color, filled=True)
            # عصابة الرأس والعين الحادة
            draw_limb(frame, (head[0] - 18, head[1] - 6), (head[0] + 18, head[1] - 4), accent_color, 7)
            eye = (head[0] + 11 * facing, head[1] - 4)
            draw_circle(frame, eye, 4, (255, 255, 255), filled=True)

            # شريطا العصابة المتطايران
            scarf_mid = (head[0] - 32 * facing, head[1] - 12 + int(9 * np.sin(breathe * 6)))
            scarf_end = (head[0] - 72 * facing, head[1] - 24 - int(12 * np.cos(breathe * 6)))
            draw_limb(frame, (head[0] - 14 * facing, head[1] - 6), scarf_mid, accent_color, 8)
            draw_limb(frame, scarf_mid, scarf_end, glow_color, 6)

            # 2. الجذع بتصميم عضلي (صدر عريض وخصر نحيف)
            draw_neon_limb(frame, chest, hip, main_color, glow_color, 16)
            draw_neon_limb(frame, neck, chest, main_color, glow_color, 22)
            # حزام قتالي عند الخصر
            draw_limb(frame, (hip[0] - 12, hip[1]), (hip[0] + 12, hip[1]), accent_color, 8)

            # 3. الساق الخلفية + الحذاء القتالي
            stride1 = np.sin(walk_phase) * 36 * walk_amp
            lift1 = max(0.0, np.cos(walk_phase)) * 24 * walk_amp
            back_knee = (cx - 10 * facing + stride1 * 0.6, cy - 44 + crouch // 2 - lift1 * 0.6)
            back_foot = (cx - 15 * facing + stride1, cy - lift1)
            draw_neon_limb(frame, hip, back_knee, main_color, glow_color, 13)
            draw_neon_limb(frame, back_knee, back_foot, main_color, glow_color, 10)
            draw_limb(frame, back_foot, (back_foot[0] + 16 * facing, back_foot[1]), accent_color, 8)

            # 4. الساق الأمامية + الركلة المتوهجة
            stride2 = np.sin(walk_phase + np.pi) * 36 * walk_amp
            lift2 = max(0.0, np.cos(walk_phase + np.pi)) * 24 * walk_amp
            stand_knee = (cx + 10 * facing + stride2 * 0.6, cy - 44 + crouch // 2 - lift2 * 0.6)
            stand_foot = (cx + 15 * facing + stride2, cy - lift2)

            kick_knee = (cx + 58 * facing, cy - 110)
            kick_foot = (cx + 130 * facing, cy - 140)
            knee_lift = np.sin(kick_amt * np.pi) * 28
            curr_knee = (
                stand_knee[0] + (kick_knee[0] - stand_knee[0]) * kick_amt,
                stand_knee[1] + (kick_knee[1] - stand_knee[1]) * kick_amt - knee_lift,
            )
            curr_foot = (
                stand_foot[0] + (kick_foot[0] - stand_foot[0]) * kick_amt,
                stand_foot[1] + (kick_foot[1] - stand_foot[1]) * kick_amt,
            )
            draw_neon_limb(frame, hip, curr_knee, main_color, glow_color, 13)
            draw_neon_limb(frame, curr_knee, curr_foot, main_color, glow_color, 10)
            draw_limb(frame, curr_foot, (curr_foot[0] + 16 * facing, curr_foot[1] - int(10 * kick_amt)), accent_color, 8)
            if kick_amt > 0.35:
                draw_circle(frame, curr_foot, int(18 * kick_amt), accent_color, filled=True)
                draw_circle(frame, curr_foot, int(10 * kick_amt), (255, 255, 255), filled=True)

            # 5. الذراع الخلفية + القبضة
            shoulder = (neck[0] + 4 * facing, neck[1] + 14)
            arm_swing = -stride2 * 0.4
            back_elbow = (shoulder[0] - 26 * facing + arm_swing, shoulder[1] + 26)
            back_hand = (shoulder[0] - 8 * facing + arm_swing * 1.3, shoulder[1] + 4)
            draw_neon_limb(frame, shoulder, back_elbow, main_color, glow_color, 11)
            draw_neon_limb(frame, back_elbow, back_hand, main_color, glow_color, 9)
            draw_circle(frame, back_hand, 7, accent_color, filled=True)

            # 6. الذراع الأمامية + القبضة المشتعلة
            guard_elbow = (shoulder[0] + 16 * facing - arm_swing, shoulder[1] + 30)
            guard_hand = (shoulder[0] + 46 * facing - arm_swing * 1.3, shoulder[1] + 4)
            punch_elbow = (shoulder[0] + 58 * facing, shoulder[1] - 2)
            punch_hand = (shoulder[0] + 120 * facing, shoulder[1] - 5)

            curr_elbow = (
                guard_elbow[0] + (punch_elbow[0] - guard_elbow[0]) * punch_amt,
                guard_elbow[1] + (punch_elbow[1] - guard_elbow[1]) * punch_amt,
            )
            curr_hand = (
                guard_hand[0] + (punch_hand[0] - guard_hand[0]) * punch_amt,
                guard_hand[1] + (punch_hand[1] - guard_hand[1]) * punch_amt,
            )
            draw_neon_limb(frame, shoulder, curr_elbow, main_color, glow_color, 11)
            draw_neon_limb(frame, curr_elbow, curr_hand, main_color, glow_color, 9)
            draw_circle(frame, curr_hand, 8, accent_color, filled=True)
            if punch_amt > 0.35:
                draw_circle(frame, curr_hand, int(18 * punch_amt), accent_color, filled=True)
                draw_circle(frame, curr_hand, int(10 * punch_amt), (255, 255, 255), filled=True)

        def draw_hud(frame, hp1, hp2):
            bar_w, bar_h = 260, 22
            # إطار أبيض رفيع حول أشرطة الطاقة
            frame[132 : 135 + bar_h + 3, 37 : 40 + bar_w + 3] = (200, 210, 230)
            frame[135 : 135 + bar_h, 40 : 40 + bar_w] = (30, 35, 50)
            fill1 = int(bar_w * np.clip(hp1, 0, 1))
            if fill1 > 0:
                frame[137 : 135 + bar_h - 2, 40 : 40 + fill1] = (0, 220, 255)

            rx = WIDTH - 40 - bar_w
            frame[132 : 135 + bar_h + 3, rx - 3 : rx + bar_w + 3] = (200, 210, 230)
            frame[135 : 135 + bar_h, rx : rx + bar_w] = (30, 35, 50)
            fill2 = int(bar_w * np.clip(hp2, 0, 1))
            if fill2 > 0:
                frame[137 : 135 + bar_h - 2, rx + (bar_w - fill2) : rx + bar_w] = (255, 60, 90)

        def make_frame(t):
            flash = 0.0
            shake_x, shake_y = 0, 0

            for idx, imp in enumerate(impacts):
                dt = t - imp
                if 0 <= dt < 0.35:
                    intensity = (1 - dt / 0.35) ** 2
                    flash = max(flash, intensity)
                    amp = 32 if idx == 3 else 18
                    shake_x += int(random.uniform(-amp, amp) * intensity)
                    shake_y += int(random.uniform(-amp, amp) * intensity)

            # نسخ الخلفية المتدرجة وإضافة توهج الانفجار
            frame = BASE_BG.copy()
            if flash > 0.01:
                flash_tint = np.array((int(120 * flash), int(40 * flash), int(60 * flash)), dtype=np.uint8)
                frame = np.clip(frame.astype(np.int16) + flash_tint, 0, 255).astype(np.uint8)

            # رسم قمر/هالة طاقة عملاقة في خلفية السماء
            draw_circle(frame, (WIDTH // 2 + shake_x // 3, 460 + shake_y // 3), 150, (45, 35, 75), filled=True)
            draw_circle(frame, (WIDTH // 2 + shake_x // 3, 460 + shake_y // 3), 130, (65, 50, 105), filled=True)

            # أرضية الساحة المضيئة مع خطوط عمق
            gy = GROUND_Y + shake_y
            if 0 <= gy < HEIGHT - 20:
                frame[gy : gy + 4, :] = (120, 180, 255)
                frame[gy + 4 : gy + 12, :] = (40, 60, 100)
                frame[gy + 12 : HEIGHT - 110, :] = (16, 20, 34)

            hit1 = get_action_curve(t, 1.5)
            hit2 = get_action_curve(t, 2.8)
            hit3 = get_action_curve(t, 4.1)
            hit4 = get_action_curve(t, 5.5, windup=0.35, recovery=0.6)

            if t < 1.0:
                dist = 310 - 135 * smoothstep(t / 1.0)
            else:
                clash_pull = max(hit1, hit2, hit3, hit4)
                dist = 175 - 105 * clash_pull

            knockback = 210 * smoothstep((t - 5.5) / 0.8) if t > 5.5 else 0

            # البطل الأزرق (هالة زرقاء + تفاصيل سماوية)
            p1_x = int((WIDTH // 2) - dist + shake_x)
            p1_y = GROUND_Y - int(65 * hit4) + shake_y
            draw_pro_fighter(
                frame, p1_x, p1_y,
                main_color=(180, 245, 255),
                glow_color=(0, 110, 180),
                accent_color=(0, 220, 255),
                facing=1,
                punch_amt=max(hit1, hit3),
                kick_amt=hit4,
                lean=max(hit1, hit3, hit4) - 0.5 * hit2,
                breathe=np.sin(t * 4.5),
            )

            # الخصم الأحمر (هالة حمراء + تفاصيل ذهبية/قرمزية)
            p2_x = int((WIDTH // 2) + dist + knockback + shake_x)
            p2_y = GROUND_Y - int(20 * smoothstep((t - 5.5) / 0.3) * (1 - smoothstep((t - 5.8) / 0.4))) + shake_y if t > 5.5 else GROUND_Y + shake_y
            draw_pro_fighter(
                frame, p2_x, p2_y,
                main_color=(255, 190, 200),
                glow_color=(170, 20, 50),
                accent_color=(255, 60, 90),
                facing=-1,
                punch_amt=hit3,
                kick_amt=hit2,
                lean=max(hit2, hit3) - 0.9 * max(hit1, hit4),
                breathe=np.cos(t * 4.5),
            )

            if 5.5 <= t <= 6.3:
                dt_shock = (t - 5.5) / 0.8
                shock_r = int(40 + 380 * smoothstep(dt_shock))
                draw_circle(frame, (WIDTH // 2, GROUND_Y - 140), shock_r, (255, 230, 120), filled=False, thickness=7)

            for p in particles:
                dt = t - p["t0"]
                if 0 <= dt < 0.85:
                    px = int(p["cx"] + p["vx"] * dt + shake_x)
                    py = int(p["cy"] + p["vy"] * dt + 480 * (dt**2) + shake_y)
                    s = max(1, int(p["size"] * (1 - dt / 0.85)))
                    x1, y1 = max(0, px), max(0, py)
                    x2, y2 = min(WIDTH, px + s), min(HEIGHT, py + s)
                    if x1 < x2 and y1 < y2:
                        frame[y1:y2, x1:x2] = p["color"]

            frame[:110, :] = (0, 0, 0)
            frame[HEIGHT - 110 :, :] = (0, 0, 0)

            hp1 = 1.0 - 0.25 * smoothstep((t - 2.8) / 0.3) - 0.15 * smoothstep((t - 4.1) / 0.3)
            hp2 = 1.0 - 0.25 * smoothstep((t - 1.5) / 0.3) - 0.15 * smoothstep((t - 4.1) / 0.3) - 0.60 * smoothstep((t - 5.5) / 0.3)
            draw_hud(frame, hp1, hp2)

            return frame

        def make_sound(t):
            pulse = 0.14 * np.sin(2 * np.pi * (60 + 14 * t) * t) * (np.sin(2 * np.pi * 4 * t) > 0)
            boom = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            for idx, imp in enumerate(impacts):
                dt = t - imp
                dur = 0.9 if idx == 3 else 0.6
                mask = (dt >= 0) & (dt < dur)
                sub_bass = np.sin(2 * np.pi * 120 * np.exp(-4 * np.maximum(0, dt)) * np.maximum(0, dt))
                blast = 0.5 * noise * np.exp(-6 * np.maximum(0, dt))
                power = 0.95 if idx == 3 else 0.7
                boom += np.where(mask, power * (0.7 * sub_bass + blast) * np.exp(-3 * np.maximum(0, dt)), 0.0)

            wave = np.clip(pulse + boom, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array((wave, wave))
            return np.column_stack((wave, wave))

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        import base64

        output_file = "anime_action_2d.mp4"
        final_video.write_videofile(
            output_file,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            temp_audiofile="temp-audio.m4a",
            remove_temp=True,
            preset="ultrafast",
            ffmpeg_params=("-pix_fmt", "yuv420p", "-movflags", "+faststart"),
            logger=None,
        )

        with open(output_file, "rb") as file:
            video_bytes = file.read()

        st.success("تم إنتاج معركة الأنمي بنجاح! شاهدها بالأسفل:")

        # عرض الفيديو بمشغل HTML5 مباشر مضمون العمل في جميع المتصفحات
        b64_video = base64.b64encode(video_bytes).decode()
        video_html = f"""
        <div style="display: flex; justify-content: center;">
            <video width="360" height="640" controls autoplay loop playsinline style="border-radius: 12px; border: 2px solid #00dcff;">
                <source src="data:video/mp4;base64,{b64_video}" type="video/mp4">
            </video>
        </div>
        """
        st.markdown(video_html, unsafe_allow_html=True)

        st.download_button(
            label="📥 تحميل الفيديو (MP4)",
            data=video_bytes,
            file_name="anime_action_2d.mp4",
            mime="video/mp4",
        )
