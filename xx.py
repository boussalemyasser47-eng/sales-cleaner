import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("🔥 صانع معارك 2D الاحترافي (مفاصل حقيقية + مؤثرات أنمي)")

if st.button("أنشئ المعركة الاحترافية الآن ⚔️"):
    with st.spinner("جاري تحريك المفاصل ورندر المؤثرات البصرية..."):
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
            count = 70 if idx == 3 else 35
            for _ in range(count):
                angle = random.uniform(0, 2 * np.pi)
                speed = random.uniform(350, 1400 if idx == 3 else 1000)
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
                if r <= x < WIDTH - r and r <= y < HEIGHT - r:
                    frame[y - r : y + r, x - r : x + r] = color

        def draw_circle(frame, center, radius, color, filled=True, thickness=4):
            cx, cy = int(center[0]), int(center[1])
            r = int(radius)
            if r <= 0:
                return
            y_min, y_max = max(0, cy - r - thickness), min(HEIGHT, cy + r + thickness + 1)
            x_min, x_max = max(0, cx - r - thickness), min(WIDTH, cx + r + thickness + 1)
            if y_min >= y_max or x_min >= x_max:
                return
            yy, xx = np.ogrid[y_min:y_max, x_min:x_max]
            dist_sq = (xx - cx) ** 2 + (yy - cy) ** 2
            if filled:
                mask = dist_sq <= r ** 2
            else:
                mask = (dist_sq <= (r + thickness // 2) ** 2) & (dist_sq >= max(0, r - thickness // 2) ** 2)
            frame[y_min:y_max, x_min:x_max][mask] = color

        def draw_pro_fighter(frame, cx, cy, main_color, glow_color, facing=1, punch_amt=0.0, kick_amt=0.0, lean=0.0, breathe=0.0):
            # حساب دورة المشي تلقائياً كلما تحركت الشخصية أفقياً (cx)
            walk_phase = cx * 0.08 * facing
            # تقليل حركة المشي عند توجيه ركلة حتى لا تتعارض الحركتان
            walk_amp = max(0.0, 1.0 - kick_amt * 1.5)

            # ارتداد خفيف للجسم للأعلى والأسفل مع كل خطوة
            step_bob = int(abs(np.sin(walk_phase)) * 8 * walk_amp)
            lean_px = int(lean * 28 * facing)
            crouch = int(breathe * 4) - step_bob

            hip = (cx, cy - 85 + crouch)
            neck = (cx + lean_px, cy - 165 + crouch)
            head = (cx + int(lean_px * 1.35), cy - 195 + crouch)

            # 1. الرأس والوشاح
            draw_circle(frame, head, 26, glow_color, filled=True)
            draw_circle(frame, head, 21, main_color, filled=True)
            eye = (head[0] + 10 * facing, head[1] - 3)
            draw_circle(frame, eye, 4, (255, 255, 255), filled=True)

            scarf_mid = (head[0] - 30 * facing, head[1] - 10 + int(8 * np.sin(breathe * 6)))
            scarf_end = (head[0] - 65 * facing, head[1] - 20 - int(10 * np.cos(breathe * 6)))
            draw_limb(frame, (head[0] - 10 * facing, head[1]), scarf_mid, (255, 50, 70), 8)
            draw_limb(frame, scarf_mid, scarf_end, (200, 30, 50), 6)

            # 2. الجذع
            draw_limb(frame, neck, hip, main_color, 14)

            # 3. الساق الخلفية (تتحرك بالتناوب وترتفع عند الخطوة)
            stride1 = np.sin(walk_phase) * 35 * walk_amp
            lift1 = max(0.0, np.cos(walk_phase)) * 22 * walk_amp

            back_knee = (cx - 10 * facing + stride1 * 0.6, cy - 42 + crouch // 2 - lift1 * 0.6)
            back_foot = (cx - 15 * facing + stride1, cy - lift1)
            draw_limb(frame, hip, back_knee, main_color, 12)
            draw_limb(frame, back_knee, back_foot, main_color, 11)

            # 4. الساق الأمامية (تتحرك عكس الساق الخلفية + تتحول لركلة بسلاسة)
            stride2 = np.sin(walk_phase + np.pi) * 35 * walk_amp
            lift2 = max(0.0, np.cos(walk_phase + np.pi)) * 22 * walk_amp

            stand_knee = (cx + 10 * facing + stride2 * 0.6, cy - 42 + crouch // 2 - lift2 * 0.6)
            stand_foot = (cx + 15 * facing + stride2, cy - lift2)

            kick_knee = (cx + 55 * facing, cy - 105)
            kick_foot = (cx + 125 * facing, cy - 135)

            knee_lift = np.sin(kick_amt * np.pi) * 25
            curr_knee = (
                stand_knee[0] + (kick_knee[0] - stand_knee[0]) * kick_amt,
                stand_knee[1] + (kick_knee[1] - stand_knee[1]) * kick_amt - knee_lift,
            )
            curr_foot = (
                stand_foot[0] + (kick_foot[0] - stand_foot[0]) * kick_amt,
                stand_foot[1] + (kick_foot[1] - stand_foot[1]) * kick_amt,
            )
            draw_limb(frame, hip, curr_knee, main_color, 12)
            draw_limb(frame, curr_knee, curr_foot, main_color, 11)
            if kick_amt > 0.4:
                draw_circle(frame, curr_foot, int(14 * kick_amt), glow_color, filled=True)

            # 5. الذراع الخلفية (تتأرجح بعكس حركة الساق الأمامية لتوازن طبيعي)
            shoulder = (neck[0], neck[1] + 12)
            arm_swing = -stride2 * 0.4
            back_elbow = (shoulder[0] - 25 * facing + arm_swing, shoulder[1] + 25)
            back_hand = (shoulder[0] - 10 * facing + arm_swing * 1.3, shoulder[1] + 5)
            draw_limb(frame, shoulder, back_elbow, main_color, 10)
            draw_limb(frame, back_elbow, back_hand, main_color, 9)

            # 6. الذراع الأمامية (تتأرجح أثناء المشي ثم تمتد للكمة)
            guard_elbow = (shoulder[0] + 15 * facing - arm_swing, shoulder[1] + 30)
            guard_hand = (shoulder[0] + 45 * facing - arm_swing * 1.3, shoulder[1] + 5)

            punch_elbow = (shoulder[0] + 55 * facing, shoulder[1] - 2)
            punch_hand = (shoulder[0] + 115 * facing, shoulder[1] - 5)

            curr_elbow = (
                guard_elbow[0] + (punch_elbow[0] - guard_elbow[0]) * punch_amt,
                guard_elbow[1] + (punch_elbow[1] - guard_elbow[1]) * punch_amt,
            )
            curr_hand = (
                guard_hand[0] + (punch_hand[0] - guard_hand[0]) * punch_amt,
                guard_hand[1] + (punch_hand[1] - guard_hand[1]) * punch_amt,
            )
            draw_limb(frame, shoulder, curr_elbow, main_color, 11)
            draw_limb(frame, curr_elbow, curr_hand, main_color, 10)
            if punch_amt > 0.4:
                draw_circle(frame, curr_hand, int(14 * punch_amt), glow_color, filled=True)

        def draw_hud(frame, hp1, hp2):
            bar_w, bar_h = 260, 22
            frame[135 : 135 + bar_h, 40 : 40 + bar_w] = (50, 60, 80)
            fill1 = int(bar_w * np.clip(hp1, 0, 1))
            if fill1 > 0:
                frame[138 : 135 + bar_h - 3, 40 : 40 + fill1] = (0, 210, 255)

            rx = WIDTH - 40 - bar_w
            frame[135 : 135 + bar_h, rx : rx + bar_w] = (50, 60, 80)
            fill2 = int(bar_w * np.clip(hp2, 0, 1))
            if fill2 > 0:
                frame[138 : 135 + bar_h - 3, rx + (bar_w - fill2) : rx + bar_w] = (255, 60, 85)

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

            bg = (min(255, int(14 + 120 * flash)), min(255, int(16 + 35 * flash)), min(255, int(26 + 55 * flash)))
            frame = np.full((HEIGHT, WIDTH, 3), bg, dtype=np.uint8)

            gy = GROUND_Y + shake_y
            if 0 <= gy < HEIGHT - 10:
                frame[gy : gy + 5, :] = (100, 130, 170)
                frame[gy + 5 : gy + 25, :] = (25, 30, 45)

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

            p1_x = int((WIDTH // 2) - dist + shake_x)
            p1_y = GROUND_Y - int(65 * hit4) + shake_y
            draw_pro_fighter(
                frame, p1_x, p1_y,
                main_color=(0, 210, 255),
                glow_color=(0, 90, 140),
                facing=1,
                punch_amt=max(hit1, hit3),
                kick_amt=hit4,
                lean=max(hit1, hit3, hit4) - 0.5 * hit2,
                breathe=np.sin(t * 4.5),
            )

            p2_x = int((WIDTH // 2) + dist + knockback + shake_x)
            p2_y = GROUND_Y - int(20 * smoothstep((t - 5.5) / 0.3) * (1 - smoothstep((t - 5.8) / 0.4))) + shake_y if t > 5.5 else GROUND_Y + shake_y
            draw_pro_fighter(
                frame, p2_x, p2_y,
                main_color=(255, 65, 85),
                glow_color=(140, 20, 40),
                facing=-1,
                punch_amt=hit3,
                kick_amt=hit2,
                lean=max(hit2, hit3) - 0.9 * max(hit1, hit4),
                breathe=np.cos(t * 4.5),
            )

            if 5.5 <= t <= 6.3:
                dt_shock = (t - 5.5) / 0.8
                shock_r = int(40 + 380 * smoothstep(dt_shock))
                draw_circle(frame, (WIDTH // 2, GROUND_Y - 140), shock_r, (255, 230, 120), filled=False, thickness=6)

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

        output_file = "pro_action_2d.mp4"
        final_video.write_videofile(
            output_file,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )

        st.success("تم إنتاج المعركة الاحترافية بنجاح!")
        st.video(output_file)

        with open(output_file, "rb") as file:
            st.download_button(
                label="تحميل الفيديو الاحترافي (MP4)",
                data=file,
                file_name="pro_action_2d.mp4",
                mime="video/mp4",
            )
