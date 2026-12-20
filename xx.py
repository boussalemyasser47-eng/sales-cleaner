import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("⚔️ مولد معارك الأنمي الملحمية (سيوف + هالة طاقة + تصادم أشعة)")

if st.button("أنشئ المعركة الملحمية الكاملة 🔥"):
    with st.spinner("جاري رندر السيوف، الهالات، وتصادم أشعة الطاقة..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 10
        FPS = 30
        GROUND_Y = 960

        impacts = (1.3, 2.2, 3.0, 3.7, 4.3, 4.8)
        palette = (
            (255, 140, 20),
            (0, 220, 255),
            (255, 240, 100),
            (255, 255, 255),
        )

        y_grad = np.reshape(np.linspace(0, 1, HEIGHT), (HEIGHT, 1, 1))
        grad_col = (
            y_grad * np.array((10, 12, 22)) + (1 - y_grad) * np.array((24, 28, 46))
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
        for imp_time in impacts:
            cx = WIDTH // 2 + random.randint(-30, 30)
            cy = GROUND_Y - 140
            for _ in range(32):
                angle = random.uniform(0, 2 * np.pi)
                speed = random.uniform(350, 1300)
                particles.append({
                    "t0": imp_time,
                    "cx": cx,
                    "cy": cy,
                    "vx": np.cos(angle) * speed,
                    "vy": np.sin(angle) * speed,
                    "size": random.randint(6, 15),
                    "color": random.choice(palette),
                })

        speed_lines = [
            {
                "y": random.randint(140, HEIGHT - 140),
                "speed": random.randint(2800, 4800),
                "len": random.randint(150, 340),
                "thick": random.randint(2, 5),
                "off": random.uniform(0, 5),
            }
            for _ in range(25)
        ]

        def draw_limb(frame, p1, p2, color, thickness=10):
            x1, y1 = int(p1[0]), int(p1[1])
            x2, y2 = int(p2[0]), int(p2[1])
            steps = max(abs(x2 - x1), abs(y2 - y1), 1)
            xs = np.linspace(x1, x2, steps).astype(int)
            ys = np.linspace(y1, y2, steps).astype(int)
            r = thickness // 2
            for x, y in zip(xs, ys):
                x_min, x_max = max(0, x - r), min(WIDTH, x + r)
                y_min, y_max = max(0, y - r), min(HEIGHT, y + r)
                if x_min < x_max and y_min < y_max:
                    frame[y_min:y_max, x_min:x_max] = color

        def draw_curve(frame, p0, p1, p2, color, thickness=11):
            ts = np.linspace(0, 1, 24)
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
        def draw_slash_arc(frame, center, radius, start_deg, end_deg, color, thickness=15):
            cx, cy = int(center[0]), int(center[1])
            angles = np.linspace(np.deg2rad(start_deg), np.deg2rad(end_deg), 22)
            for idx, ang in enumerate(angles):
                taper = np.sin((idx / max(1, len(angles) - 1)) * np.pi)
                r_thick = max(2, int((thickness * taper) // 2))
                px = int(cx + np.cos(ang) * radius)
                py = int(cy + np.sin(ang) * radius)
                x1, x2 = max(0, px - r_thick), min(WIDTH, px + r_thick)
                y1, y2 = max(0, py - r_thick), min(HEIGHT, py + r_thick)
                if x1 < x2 and y1 < y2:
                    frame[y1:y2, x1:x2] = color

        def draw_energy_aura(frame, cx, cy, outer_color, inner_color, t):
            for i in range(14):
                seed = i * 17.3
                life = (t * 2.5 + i * 0.14) % 1.0
                ox = int(np.sin(seed + t * 5) * 48 * (1 - life * 0.4))
                ay = int(cy - life * 240)
                w = max(3, int(14 * (1 - life)))
                h = max(10, int(45 * (1 - life)))
                x1, x2 = max(0, cx + ox - w), min(WIDTH, cx + ox + w)
                y1, y2 = max(0, ay - h), min(HEIGHT, ay)
                if x1 < x2 and y1 < y2:
                    frame[y1:y2, x1:x2] = outer_color if i % 2 == 0 else inner_color

        def apply_bloom(frame, strength=0.35):
            bright = np.maximum(0, frame.astype(np.int16) - 150).astype(np.uint8)
            small = bright[::8, ::8]
            glow = np.repeat(np.repeat(small, 8, axis=0), 8, axis=1)[:HEIGHT, :WIDTH]
            return np.clip(frame.astype(np.int16) + (glow * strength).astype(np.int16), 0, 255).astype(np.uint8)

        def apply_camera(frame, zoom, focus_x, focus_y):
            if zoom <= 1.01 and focus_x == WIDTH // 2 and focus_y == HEIGHT // 2:
                return frame
            crop_w = int(WIDTH / zoom)
            crop_h = int(HEIGHT / zoom)
            x1 = int(np.clip(focus_x - crop_w // 2, 0, WIDTH - crop_w))
            y1 = int(np.clip(focus_y - crop_h // 2, 0, HEIGHT - crop_h))
            cropped = frame[y1 : y1 + crop_h, x1 : x1 + crop_w]
            row_idx = (np.arange(HEIGHT) * crop_h // HEIGHT)
            col_idx = (np.arange(WIDTH) * crop_w // WIDTH)
            return cropped[np.reshape(row_idx, (-1, 1)), np.reshape(col_idx, (1, -1))]

        def draw_anime_warrior(frame, cx, cy, color, sword_glow, facing=1, slash=0.0, beam_pose=False, hollow_head=True, t=0.0):
            idle_bounce = np.sin(t * 9.0) * 7
            stance_crouch = 18 + int(idle_bounce) + (15 if beam_pose else int(slash * 10))
            lean = int((24 + (35 if beam_pose else slash * 32)) * facing)

            hip = (cx - 6 * facing, cy - 88 + stance_crouch)
            spine_mid = (cx + lean * 0.4 - 8 * facing, cy - 128 + stance_crouch)
            neck = (cx + lean, cy - 162 + stance_crouch)
            head = (cx + int(lean * 1.25), cy - 194 + stance_crouch)

            if hollow_head:
                draw_circle(frame, head, 23, color, filled=False, thickness=7)
            else:
                draw_circle(frame, head, 23, color, filled=True)

            draw_curve(frame, neck, spine_mid, hip, color, 11)

            walk_phase = cx * 0.08 * facing
            walk_amp = 0.0 if beam_pose else max(0.0, 1.0 - slash * 1.5)
            s1 = np.sin(walk_phase) * 28 * walk_amp
            k1 = (cx - 30 * facing + s1 * 0.5, cy - 46 + stance_crouch // 2)
            f1 = (cx - 46 * facing + s1, cy)
            draw_curve(frame, hip, k1, f1, color, 10)

            s2 = np.sin(walk_phase + np.pi) * 28 * walk_amp
            k2 = (cx + 26 * facing + s2 * 0.5, cy - 46 + stance_crouch // 2)
            f2 = (cx + 42 * facing + s2, cy)
            draw_curve(frame, hip, k2, f2, color, 10)

            sh = (neck[0], neck[1] + 8)

            if beam_pose:
                hand_pos = (sh[0] + 68 * facing, sh[1] + 10)
                elbow_pos = (sh[0] + 34 * facing, sh[1] + 22)
                draw_curve(frame, sh, elbow_pos, hand_pos, color, 10)
                draw_circle(frame, hand_pos, 26 + int(6 * np.sin(t * 25)), sword_glow, filled=True)
                draw_circle(frame, hand_pos, 15, (255, 255, 255), filled=True)
                return hand_pos
            else:
                be = (sh[0] - 28 * facing, sh[1] + 18)
                bh = (sh[0] - 14 * facing, sh[1] - 10)
                draw_curve(frame, sh, be, bh, color, 9)

                ge = (sh[0] + 20 * facing, sh[1] + 18)
                gh = (sh[0] + 48 * facing, sh[1] - 4)
                pe = (sh[0] + 55 * facing, sh[1] - 6)
                ph = (sh[0] + 95 * facing, sh[1] - 4)

                ce = (ge[0] + (pe[0] - ge[0]) * slash, ge[1] + (pe[1] - ge[1]) * slash)
                ch = (gh[0] + (ph[0] - gh[0]) * slash, gh[1] + (ph[1] - gh[1]) * slash)
                draw_curve(frame, sh, ce, ch, color, 9)

                sword_angle = np.deg2rad((-65 + slash * 135) * facing)
                tip = (
                    ch[0] + np.sin(sword_angle) * 145,
                    ch[1] - np.cos(sword_angle) * 145,
                )
                draw_limb(frame, ch, tip, sword_glow, 16)
                draw_limb(frame, ch, tip, (255, 255, 255), 6)
                return tip
        def make_frame(t):
            flash = 0.0
            shake_x, shake_y = 0, 0
            impact_frame = False

            for imp in impacts:
                dt = t - imp
                if 0 <= dt < 0.035:
                    impact_frame = True
                if 0 <= dt < 0.22:
                    intensity = (1 - dt / 0.22) ** 2
                    flash = max(flash, intensity * 0.6)
                    shake_x += int(random.uniform(-16, 16) * intensity)
                    shake_y += int(random.uniform(-16, 16) * intensity)

            if 6.8 <= t <= 9.5:
                shake_x += random.randint(-10, 10)
                shake_y += random.randint(-10, 10)

            frame = BASE_BG.copy()
            if flash > 0.01:
                tint = np.array((int(80 * flash), int(45 * flash), int(20 * flash)), dtype=np.uint8)
                frame = np.clip(frame.astype(np.int16) + tint, 0, 255).astype(np.uint8)

            h_list = [get_hit(t, imp, span=0.2) for imp in impacts]
            active_hit = max(h_list)

            if (3.5 <= t <= 5.0) or (6.8 <= t <= 9.6):
                for line in speed_lines:
                    lx = int(((t + line["off"]) * line["speed"]) % (WIDTH + line["len"]) - line["len"])
                    ly = line["y"]
                    x1, x2 = max(0, lx), min(WIDTH, lx + line["len"])
                    if x1 < x2:
                        frame[ly : ly + line["thick"], x1:x2] = (140, 180, 240)

            gy = GROUND_Y + shake_y
            if 0 <= gy < HEIGHT - 20:
                frame[gy : gy + 5, :] = (255, 150, 40)
                frame[gy + 5 : HEIGHT - 110, :] = (18, 22, 34)

            is_beam_phase = t >= 5.3

            if t < 1.0:
                dist = 290 - 135 * smoothstep(t / 1.0)
            elif not is_beam_phase:
                dist = 155 - 80 * active_hit
            else:
                retreat = smoothstep((t - 5.3) / 0.6)
                dist = 155 + 95 * retreat

            knockback = 220 * smoothstep((t - 9.2) / 0.7) if t > 9.2 else 0

            p1_x = int((WIDTH // 2) - dist + shake_x)
            p1_y = GROUND_Y + shake_y
            p2_x = int((WIDTH // 2) + dist + knockback + shake_x)
            p2_y = GROUND_Y + shake_y

            if 5.3 <= t <= 9.2:
                draw_energy_aura(frame, p1_x, p1_y, (255, 120, 20), (255, 230, 80), t)
                draw_energy_aura(frame, p2_x, p2_y, (0, 160, 255), (140, 240, 255), t + 0.5)

            p1_slash = max(h_list[0], h_list[2], h_list[4]) if not is_beam_phase else 0.0
            p2_slash = max(h_list[1], h_list[3], h_list[5]) if not is_beam_phase else 0.0

            p1_pt = draw_anime_warrior(
                frame, p1_x, p1_y,
                color=(255, 140, 30),
                sword_glow=(255, 180, 30),
                facing=1,
                slash=p1_slash,
                beam_pose=is_beam_phase,
                hollow_head=True,
                t=t,
            )

            p2_pt = draw_anime_warrior(
                frame, p2_x, p2_y,
                color=(0, 210, 255),
                sword_glow=(0, 180, 255),
                facing=-1,
                slash=p2_slash,
                beam_pose=is_beam_phase,
                hollow_head=False,
                t=t,
            )

            if p1_slash > 0.35:
                draw_slash_arc(frame, (p1_x + 45, p1_y - 140), 125, -60, 50, (255, 220, 90), 18)
            if p2_slash > 0.35:
                draw_slash_arc(frame, (p2_x - 45, p2_y - 140), 125, 130, 240, (100, 230, 255), 18)

            if 6.8 <= t <= 9.4:
                beam_grow = smoothstep((t - 6.8) / 0.35)
                push = smoothstep((t - 8.2) / 1.0) if t > 8.2 else 0.0
                clash_x = int((WIDTH // 2) + push * 230 + shake_x)
                clash_y = int(p1_pt[1])

                b_thick = int((34 + 8 * np.sin(t * 40)) * beam_grow)
                core_thick = max(4, b_thick // 2)

                bx1 = int(p1_pt[0])
                if bx1 < clash_x:
                    frame[clash_y - b_thick : clash_y + b_thick, bx1:clash_x] = (255, 130, 20)
                    frame[clash_y - core_thick : clash_y + core_thick, bx1:clash_x] = (255, 255, 255)

                bx2 = int(p2_pt[0])
                if clash_x < bx2:
                    frame[clash_y - b_thick : clash_y + b_thick, clash_x:bx2] = (0, 190, 255)
                    frame[clash_y - core_thick : clash_y + core_thick, clash_x:bx2] = (255, 255, 255)

                clash_r = int((48 + 12 * np.cos(t * 35)) * beam_grow)
                draw_circle(frame, (clash_x, clash_y), clash_r + 14, (255, 180, 60), filled=True)
                draw_circle(frame, (clash_x, clash_y), clash_r, (255, 255, 255), filled=True)

            for p in particles:
                dt = t - p["t0"]
                if 0 <= dt < 0.75:
                    px = int(p["cx"] + p["vx"] * dt + shake_x)
                    py = int(p["cy"] + p["vy"] * dt + 480 * (dt**2) + shake_y)
                    s = max(2, int(p["size"] * (1 - dt / 0.75)))
                    x1, y1 = max(0, px), max(0, py)
                    x2, y2 = min(WIDTH, px + s), min(HEIGHT, py + s)
                    if x1 < x2 and y1 < y2:
                        frame[y1:y2, x1:x2] = p["color"]

            if impact_frame:
                frame = 255 - frame

            cam_zoom = 1.0
            cam_fx = WIDTH // 2
            cam_fy = GROUND_Y - 135

            if t < 1.1:
                cam_zoom = 1.25
                cam_fx = p1_x + 50
            elif 5.4 <= t <= 6.7:
                cam_zoom = 1.32
                cam_fx = p1_x + 30
            elif 6.8 <= t <= 9.2:
                cam_zoom = 1.22

            frame = apply_camera(frame, cam_zoom, cam_fx, cam_fy)
            frame = apply_bloom(frame, strength=0.4)

            frame[:110, :] = (0, 0, 0)
            frame[HEIGHT - 110 :, :] = (0, 0, 0)
            return frame

        def make_sound(t):
            notes = np.array((220.0, 261.6, 329.6, 392.0, 329.6, 261.6, 440.0, 392.0))
            step_idx = np.asarray(t * 8, dtype=int) % len(notes)
            melody_freq = notes[step_idx]
            synth = 0.08 * np.sign(np.sin(2 * np.pi * melody_freq * t)) * np.exp(-3 * ((t * 8) % 1))
            kick_drum = 0.2 * np.sin(2 * np.pi * 110 * np.exp(-12 * ((t * 4) % 1)) * ((t * 4) % 1))

            boom = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            for imp in impacts:
                dt = t - imp
                mask = (dt >= 0) & (dt < 0.35)
                clash_ring = np.sin(2 * np.pi * 880 * np.maximum(0, dt)) * np.exp(-12 * np.maximum(0, dt))
                blast = 0.4 * noise * np.exp(-8 * np.maximum(0, dt))
                boom += np.where(mask, 0.7 * (0.5 * clash_ring + blast), 0.0)

            beam_mask = (t >= 6.8) & (t <= 9.5)
            beam_hum = 0.35 * np.sin(2 * np.pi * 140 * t) + 0.25 * noise
            boom += np.where(beam_mask, beam_hum, 0.0)

            wave = np.clip(synth + kick_drum + boom, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array((wave, wave))
            return np.column_stack((wave, wave))

        import base64

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "epic_anime_battle.mp4"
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

        st.success("تم إنتاج المعركة الملحمية الكاملة بنجاح!")

        b64_video = base64.b64encode(video_bytes).decode()
        video_html = f"""
        <div style="display: flex; justify-content: center;">
            <video width="360" height="640" controls autoplay loop playsinline style="border-radius: 12px; border: 2px solid #ff8c1e;">
                <source src="data:video/mp4;base64,{b64_video}" type="video/mp4">
            </video>
        </div>
        """
        st.markdown(video_html, unsafe_allow_html=True)

        st.download_button(
            label="📥 تحميل المعركة الملحمية (MP4)",
            data=video_bytes,
            file_name="epic_anime_battle.mp4",
            mime="video/mp4",
        )
