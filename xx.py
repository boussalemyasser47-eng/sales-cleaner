import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("🎬 صانع معارك الأنمي السينمائية (كاميرا ديناميكية + مؤثرات)")

if st.button("أنشئ معركة الأنمي السينمائية 🔥"):
    with st.spinner("جاري تحريك الكاميرا والمؤثرات البصرية والموسيقى..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 8
        FPS = 30
        GROUND_Y = 950

        impacts = (1.4, 2.6, 3.6, 4.4, 5.0, 5.5, 5.9, 6.2, 6.5, 7.1)
        palette = (
            (255, 110, 20),
            (0, 220, 255),
            (50, 255, 100),
            (255, 230, 50),
        )

        y_grad = np.reshape(np.linspace(0, 1, HEIGHT), (HEIGHT, 1, 1))
        grad_col = (
            y_grad * np.array((12, 15, 26)) + (1 - y_grad) * np.array((28, 32, 50))
        ).astype(np.uint8)
        BASE_BG = np.repeat(grad_col, WIDTH, axis=1)

        def smoothstep(x):
            x = np.clip(x, 0.0, 1.0)
            return x * x * (3.0 - 2.0 * x)

        def get_hit(t, hit_time, span=0.22):
            if hit_time - span <= t <= hit_time:
                return smoothstep((t - (hit_time - span)) / span)
            elif hit_time < t <= hit_time + span:
                return 1.0 - smoothstep((t - hit_time) / span)
            return 0.0

        particles = []
        for idx, imp_time in enumerate(impacts):
            cx = WIDTH // 2 + random.randint(-40, 40)
            cy = GROUND_Y - 140
            count = 70 if idx == len(impacts) - 1 else 28
            for _ in range(count):
                angle = random.uniform(0, 2 * np.pi)
                speed = random.uniform(350, 1450)
                particles.append({
                    "t0": imp_time,
                    "cx": cx,
                    "cy": cy,
                    "vx": np.cos(angle) * speed,
                    "vy": np.sin(angle) * speed,
                    "size": random.randint(7, 16),
                    "color": random.choice(palette),
                })

        # تجهيز خطوط السرعة الجانبية (Anime Speed Lines)
        speed_lines = [
            {
                "y": random.randint(150, HEIGHT - 150),
                "speed": random.randint(2500, 4500),
                "len": random.randint(140, 320),
                "thick": random.randint(2, 5),
                "off": random.uniform(0, 5),
            }
            for _ in range(22)
        ]

        def draw_curve(frame, p0, p1, p2, color, thickness=11):
            ts = np.linspace(0, 1, 26)
            r = thickness // 2
            for t_val in ts:
                bx = int((1 - t_val) ** 2 * p0[0] + 2 * (1 - t_val) * t_val * p1[0] + t_val ** 2 * p2[0])
                by = int((1 - t_val) ** 2 * p0[1] + 2 * (1 - t_val) * t_val * p1[1] + t_val ** 2 * p2[1])
                x_min, x_max = max(0, bx - r), min(WIDTH, bx + r)
                y_min, y_max = max(0, by - r), min(HEIGHT, by + r)
                if x_min < x_max and y_min < y_max:
                    frame[y_min:y_max, x_min:x_max] = color

        def draw_circle(frame, center, radius, color, filled=True, thickness=4):
            cx, cy = int(center[0]), int(center[1])
            r = int(radius)
            if r <= 0:
                return
            pad = r + thickness
            y_min, y_max = max(0, cy - pad), min(HEIGHT, cy + pad + 1)
            x_min, x_max = max(0, cx - pad), min(WIDTH, cx + pad + 1)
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
        # 1. رسم قوس ضربة أنمي حاد (Slash Arc) عند اللكمات والركلات
        def draw_slash_arc(frame, center, radius, start_deg, end_deg, color, thickness=14):
            cx, cy = int(center[0]), int(center[1])
            angles = np.linspace(np.deg2rad(start_deg), np.deg2rad(end_deg), 25)
            for idx, ang in enumerate(angles):
                # تدرج السماكة ليكون القوس مدبباً من الأطراف وعريضاً في المنتصف
                taper = np.sin((idx / max(1, len(angles) - 1)) * np.pi)
                r_thick = max(2, int((thickness * taper) // 2))
                px = int(cx + np.cos(ang) * radius)
                py = int(cy + np.sin(ang) * radius)
                x1, x2 = max(0, px - r_thick), min(WIDTH, px + r_thick)
                y1, y2 = max(0, py - r_thick), min(HEIGHT, py + r_thick)
                if x1 < x2 and y1 < y2:
                    frame[y1:y2, x1:x2] = color

        # 2. رسم غبار الأرضية وتصدعاتها عند القفز والضربات
        def draw_ground_impact(frame, cx, cy, progress, color=(150, 160, 180)):
            if progress <= 0 or progress >= 1:
                return
            spread = int(120 * progress)
            size = max(2, int(18 * (1 - progress)))
            for side in (-1, 1):
                dx = int(cx + side * spread)
                dy = int(cy - 25 * np.sin(progress * np.pi))
                draw_circle(frame, (dx, dy), size, color, filled=True)

        def rotate_pt(pt, center, angle_rad):
            ox, oy = center
            px, py = pt
            qx = ox + np.cos(angle_rad) * (px - ox) - np.sin(angle_rad) * (py - oy)
            qy = oy + np.sin(angle_rad) * (px - ox) + np.cos(angle_rad) * (py - oy)
            return (qx, qy)

        # دالة تطبيق الكاميرا السينمائية (Zoom + Pan) على الإطار بالكامل
        def apply_camera(frame, zoom, focus_x, focus_y):
            if zoom <= 1.01 and focus_x == WIDTH // 2 and focus_y == HEIGHT // 2:
                return frame
            crop_w = int(WIDTH / zoom)
            crop_h = int(HEIGHT / zoom)
            x1 = int(np.clip(focus_x - crop_w // 2, 0, WIDTH - crop_w))
            y1 = int(np.clip(focus_y - crop_h // 2, 0, HEIGHT - crop_h))
            cropped = frame[y1 : y1 + crop_h, x1 : x1 + crop_w]
            # تكبير سريع باستخدام Nearest-Neighbor للحفاظ على حدة خطوط الأنمي وسرعة الرندر
            row_idx = (np.arange(HEIGHT) * crop_h // HEIGHT)
            col_idx = (np.arange(WIDTH) * crop_w // WIDTH)
            return cropped[np.reshape(row_idx, (-1, 1)), np.reshape(col_idx, (1, -1))]

        def draw_becker_fighter(frame, cx, cy, color, facing=1, punch=0.0, kick=0.0, flip_angle=0.0, hollow_head=True, t=0.0):
            ghost_steps = ((0.03, 0.25), (0.015, 0.5)) if (punch > 0.2 or kick > 0.2 or abs(flip_angle) > 0.1) else ()
            layers = (
                (ghost_steps[0][0], tuple(int(c * 0.25) for c in color)),
                (ghost_steps[1][0], tuple(int(c * 0.5) for c in color)),
                (0.0, color),
            ) if ghost_steps else ((0.0, color),)

            for dt_lag, layer_col in layers:
                t_eff = max(0.0, t - dt_lag)
                cx_eff = cx - int(dt_lag * 350 * facing * max(punch, kick))
                ang_eff = max(0.0, flip_angle - dt_lag * 10.0) if abs(flip_angle) > 0.01 else 0.0

                pivot = (cx_eff, cy - 105)
                def tr(pt):
                    return rotate_pt(pt, pivot, ang_eff) if abs(ang_eff) > 0.01 else pt

                idle_bounce = np.sin(t_eff * 9.0) * 8
                attack_drive = max(punch, kick)
                stance_crouch = 18 + int(idle_bounce) + int(attack_drive * 12)
                lean = int((22 + attack_drive * 38) * facing)

                hip = tr((cx_eff - 6 * facing, cy - 88 + stance_crouch))
                spine_mid = tr((cx_eff + lean * 0.4 - 8 * facing, cy - 128 + stance_crouch))
                neck = tr((cx_eff + lean, cy - 162 + stance_crouch))
                head = tr((cx_eff + int(lean * 1.25), cy - 194 + stance_crouch))

                if hollow_head:
                    draw_circle(frame, head, 23, layer_col, filled=False, thickness=7)
                else:
                    draw_circle(frame, head, 23, layer_col, filled=True)

                draw_curve(frame, neck, spine_mid, hip, layer_col, 11)

                walk_phase = cx_eff * 0.09 * facing
                walk_amp = max(0.0, 1.0 - attack_drive * 1.5)
                s1 = np.sin(walk_phase) * 32 * walk_amp
                l1 = max(0.0, np.cos(walk_phase)) * 24 * walk_amp

                k1 = tr((cx_eff - 28 * facing + s1 * 0.6, cy - 46 + stance_crouch // 2 - l1 * 0.6))
                f1 = tr((cx_eff - 42 * facing + s1, cy - l1))
                draw_curve(frame, hip, k1, f1, layer_col, 10)

                s2 = np.sin(walk_phase + np.pi) * 32 * walk_amp
                l2 = max(0.0, np.cos(walk_phase + np.pi)) * 24 * walk_amp
                sk2 = (cx_eff + 24 * facing + s2 * 0.6, cy - 46 + stance_crouch // 2 - l2 * 0.6)
                sf2 = (cx_eff + 36 * facing + s2, cy - l2)

                kk2 = (cx_eff + 65 * facing, cy - 125)
                kf2 = (cx_eff + 140 * facing, cy - 145)
                ck2 = tr((sk2[0] + (kk2[0] - sk2[0]) * kick, sk2[1] + (kk2[1] - sk2[1]) * kick))
                cf2 = tr((sf2[0] + (kf2[0] - sf2[0]) * kick, sf2[1] + (kf2[1] - sf2[1]) * kick))
                draw_curve(frame, hip, ck2, cf2, layer_col, 10)

                sh = (neck[0], neck[1] + 8)
                be = tr((sh[0] - 28 * facing, sh[1] + 18 + int(idle_bounce * 0.5)))
                bh = tr((sh[0] - 12 * facing, sh[1] - 12 + int(idle_bounce * 0.5)))
                draw_curve(frame, sh, be, bh, layer_col, 9)

                ge = (sh[0] + 22 * facing, sh[1] + 22 - int(idle_bounce * 0.5))
                gh = (sh[0] + 52 * facing, sh[1] - 6 - int(idle_bounce * 0.5))
                pe = (sh[0] + 65 * facing, sh[1] - 10)
                ph = (sh[0] + 135 * facing, sh[1] - 8)

                ce = tr((ge[0] + (pe[0] - ge[0]) * punch, ge[1] + (pe[1] - ge[1]) * punch))
                ch = tr((gh[0] + (ph[0] - gh[0]) * punch, gh[1] + (ph[1] - gh[1]) * punch))
                draw_curve(frame, sh, ce, ch, layer_col, 9)
        def make_frame(t):
            flash = 0.0
            shake_x, shake_y = 0, 0
            impact_frame = False

            for idx, imp in enumerate(impacts):
                dt = t - imp
                if 0 <= dt < 0.04:
                    impact_frame = True  # ومضة صدمة الأنمي (Impact Frame) لجزء من الثانية!
                if 0 <= dt < 0.25:
                    intensity = (1 - dt / 0.25) ** 2
                    flash = max(flash, intensity * 0.7)
                    amp = 32 if idx == len(impacts) - 1 else 15
                    shake_x += int(random.uniform(-amp, amp) * intensity)
                    shake_y += int(random.uniform(-amp, amp) * intensity)

            frame = BASE_BG.copy()
            if flash > 0.01:
                tint = np.array((int(90 * flash), int(50 * flash), int(20 * flash)), dtype=np.uint8)
                frame = np.clip(frame.astype(np.int16) + tint, 0, 255).astype(np.uint8)

            h_list = [get_hit(t, imp, span=0.2) for imp in impacts]
            active_hit = max(h_list)

            # رسم خطوط السرعة الجانبية عند الهجمات المتسارعة (من الثانية 4.2 إلى 7.5)
            if 4.2 <= t <= 7.5 or active_hit > 0.3:
                for line in speed_lines:
                    lx = int(((t + line["off"]) * line["speed"]) % (WIDTH + line["len"]) - line["len"])
                    ly = line["y"]
                    x1, x2 = max(0, lx), min(WIDTH, lx + line["len"])
                    if x1 < x2:
                        frame[ly : ly + line["thick"], x1:x2] = (160, 200, 255)

            gy = GROUND_Y + shake_y
            if 0 <= gy < HEIGHT - 20:
                frame[gy : gy + 5, :] = (255, 140, 40)
                frame[gy + 5 : HEIGHT - 110, :] = (20, 24, 36)

            for b_idx in range(4):
                bx = 120 + b_idx * 160 + shake_x // 2
                by = 320 + int(25 * np.sin(t * 4 + b_idx)) + shake_y // 2
                bs = 36
                frame[by : by + bs, bx : bx + bs] = (45, 55, 80)
                frame[by + 4 : by + bs - 4, bx + 4 : bx + bs - 4] = (255, 130, 30) if int(t * 5) % 4 == b_idx else (30, 38, 58)

            p1_punch = max(h_list[0], h_list[2], h_list[4], h_list[6], h_list[8])
            p1_kick = max(h_list[1], h_list[9])
            p2_punch = max(h_list[3], h_list[7])
            p2_kick = h_list[5]

            flip1 = 0.0
            jump1 = 0
            if 6.6 <= t <= 7.2:
                prog = smoothstep((t - 6.6) / 0.6)
                flip1 = prog * 2 * np.pi
                jump1 = int(np.sin(prog * np.pi) * 180)

            if t < 1.0:
                dist = 300 - 140 * smoothstep(t / 1.0)
            else:
                dist = 160 - 95 * active_hit

            knockback = 230 * smoothstep((t - 7.1) / 0.7) if t > 7.1 else 0

            p1_x = int((WIDTH // 2) - dist + shake_x)
            p1_y = GROUND_Y - jump1 + shake_y
            draw_becker_fighter(
                frame, p1_x, p1_y,
                color=(255, 130, 20),
                facing=1,
                punch=p1_punch,
                kick=p1_kick,
                flip_angle=flip1,
                hollow_head=True,
                t=t,
            )

            p2_x = int((WIDTH // 2) + dist + knockback + shake_x)
            p2_y = GROUND_Y + shake_y
            draw_becker_fighter(
                frame, p2_x, p2_y,
                color=(0, 200, 255),
                facing=-1,
                punch=p2_punch,
                kick=p2_kick,
                flip_angle=0.0,
                hollow_head=False,
                t=t,
            )
            # إظهار قوس الضربة (Slash Arc) عند لكمات البرتقالي وركلات الأزرق
            if p1_punch > 0.4:
                draw_slash_arc(frame, (p1_x + 40, p1_y - 130), 110, -50, 40, (255, 220, 100), 16)
            if p2_kick > 0.4:
                draw_slash_arc(frame, (p2_x - 40, p2_y - 120), 120, 140, 230, (120, 230, 255), 16)

            # إظهار غبار الأرضية عند لحظة الهبوط من الشقلبة (الثانية 7.1)
            if 7.1 <= t <= 7.7:
                draw_ground_impact(frame, p1_x, GROUND_Y, (t - 7.1) / 0.6)

            if 7.1 <= t <= 7.8:
                sr = int(30 + 360 * smoothstep((t - 7.1) / 0.7))
                draw_circle(frame, (WIDTH // 2, GROUND_Y - 130), sr, (255, 160, 40), filled=False, thickness=7)

            for p in particles:
                dt = t - p["t0"]
                if 0 <= dt < 0.75:
                    px = int(p["cx"] + p["vx"] * dt + shake_x)
                    py = int(p["cy"] + p["vy"] * dt + 500 * (dt**2) + shake_y)
                    s = max(2, int(p["size"] * (1 - dt / 0.75)))
                    x1, y1 = max(0, px), max(0, py)
                    x2, y2 = min(WIDTH, px + s), min(HEIGHT, py + s)
                    if x1 < x2 and y1 < y2:
                        frame[y1:y2, x1:x2] = p["color"]

            # ومضة صدمة الأنمي (عكس الألوان لجزء من الثانية عند الضربات القوية)
            if impact_frame:
                frame = 255 - frame

            # حساب حركات الكاميرا السينمائية (تكبير Zoom + كاميرا جانبية Pan)
            cam_zoom = 1.0
            cam_fx = WIDTH // 2
            cam_fy = GROUND_Y - 130

            if t < 1.2:
                # لقطة جانبية تتابع البطل البرتقالي عند الدخول
                cam_zoom = 1.25
                cam_fx = p1_x + 60
            elif 4.8 <= t <= 6.5:
                # تكبير تدريجي أثناء سلسلة الضربات المتسارعة (Combo)
                cam_zoom = 1.15 + 0.25 * smoothstep((t - 4.8) / 1.7)
            elif 6.6 <= t <= 7.4:
                # تكبير قوي يتتبع الشقلبة الهوائية والضربة القاضية!
                cam_zoom = 1.38
                cam_fy = p1_y - 90

            frame = apply_camera(frame, cam_zoom, cam_fx, cam_fy)

            # رسم الأشرطة السينمائية بعد الكاميرا لتبقى ثابتة
            frame[:110, :] = (0, 0, 0)
            frame[HEIGHT - 110 :, :] = (0, 0, 0)
            return frame

        def make_sound(t):
            # لحن أكشن إلكتروني متصاعد (Arpeggio Synth) + طبول + ضربات بيس
            notes = np.array((220.0, 261.6, 329.6, 392.0, 329.6, 261.6, 440.0, 392.0))
            step_idx = np.asarray(t * 8, dtype=int) % len(notes)
            melody_freq = notes[step_idx]
            synth = 0.09 * np.sign(np.sin(2 * np.pi * melody_freq * t)) * np.exp(-3 * ((t * 8) % 1))

            # إيقاع طبول سريع (Kick & Hi-hat)
            kick_drum = 0.22 * np.sin(2 * np.pi * 110 * np.exp(-12 * ((t * 4) % 1)) * ((t * 4) % 1))

            boom = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            for idx, imp in enumerate(impacts):
                dt = t - imp
                dur = 0.75 if idx == len(impacts) - 1 else 0.35
                mask = (dt >= 0) & (dt < dur)
                sub = np.sin(2 * np.pi * 130 * np.exp(-5 * np.maximum(0, dt)) * np.maximum(0, dt))
                blast = 0.45 * noise * np.exp(-8 * np.maximum(0, dt))
                boom += np.where(mask, 0.75 * (0.7 * sub + blast) * np.exp(-4 * np.maximum(0, dt)), 0.0)

            wave = np.clip(synth + kick_drum + boom, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array((wave, wave))
            return np.column_stack((wave, wave))

        import base64

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "anime_camera_action.mp4"
        final_video.write_videofile(
            output_file,
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            pixel_format="yuv420p",
            logger=None,
        )

        with open(output_file, "rb") as file:
            video_bytes = file.read()

        st.success("تم إنتاج معركة الأنمي السينمائية بنجاح!")

        b64_video = base64.b64encode(video_bytes).decode()
        video_html = f"""
        <div style="display: flex; justify-content: center;">
            <video width="360" height="640" controls autoplay loop playsinline style="border-radius: 12px; border: 2px solid #ff8214;">
                <source src="data:video/mp4;base64,{b64_video}" type="video/mp4">
            </video>
        </div>
        """
        st.markdown(video_html, unsafe_allow_html=True)

        st.download_button(
            label="📥 تحميل الفيديو السينمائي (MP4)",
            data=video_bytes,
            file_name="anime_camera_action.mp4",
            mime="video/mp4",
        )
