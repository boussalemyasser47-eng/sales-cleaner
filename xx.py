import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("🎬 صانع مشاهد الأنمي القصصية (فيزياء ومنصات وتفاعل)")

if st.button("أنشئ المشهد القصصي المنطقي 🔥"):
    with st.spinner("جاري إخراج الفصول وتطبيق الفيزياء ورندر الفيديو..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 11
        FPS = 30
        GROUND_Y = 980

        # إحداثيات المنصة المعلقة وجدران الساحة
        PLAT_X1, PLAT_X2, PLAT_Y = 380, 620, 740
        WALL_LEFT, WALL_RIGHT = 60, WIDTH - 60

        y_grad = np.reshape(np.linspace(0, 1, HEIGHT), (HEIGHT, 1, 1))
        grad_col = (
            y_grad * np.array((12, 16, 28)) + (1 - y_grad) * np.array((26, 32, 52))
        ).astype(np.uint8)
        BASE_BG = np.repeat(grad_col, WIDTH, axis=1)

        def smoothstep(x):
            x = np.clip(x, 0.0, 1.0)
            return x * x * (3.0 - 2.0 * x)

        def lerp(a, b, t):
            return a + (b - a) * np.clip(t, 0.0, 1.0)

        def get_pulse(t, peak_t, width=0.25):
            if peak_t - width <= t <= peak_t:
                return smoothstep((t - (peak_t - width)) / width)
            elif peak_t < t <= peak_t + width:
                return 1.0 - smoothstep((t - peak_t) / width)
            return 0.0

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
        def apply_camera(frame, zoom, focus_x, focus_y):
            if zoom <= 1.01:
                return frame
            crop_w = int(WIDTH / zoom)
            crop_h = int(HEIGHT / zoom)
            x1 = int(np.clip(focus_x - crop_w // 2, 0, WIDTH - crop_w))
            y1 = int(np.clip(focus_y - crop_h // 2, 0, HEIGHT - crop_h))
            cropped = frame[y1 : y1 + crop_h, x1 : x1 + crop_w]
            row_idx = (np.arange(HEIGHT) * crop_h // HEIGHT)
            col_idx = (np.arange(WIDTH) * crop_w // WIDTH)
            return cropped[np.reshape(row_idx, (-1, 1)), np.reshape(col_idx, (1, -1))]

        # دالة رسم المقاتل بحالات منطقية (وقوف، قفز في الهواء، هجوم، أو سقوط على الأرض)
        def draw_story_fighter(frame, cx, cy, color, facing=1, state="idle", action_amt=0.0, hollow_head=True, t=0.0):
            cx, cy = int(cx), int(cy)

            # حالة السقوط الممدد على الأرض بعد الارتطام بالجدار!
            if state == "fallen":
                head = (cx - 65 * facing, cy - 22)
                hip = (cx + 15 * facing, cy - 18)
                foot = (cx + 85 * facing, cy - 12)
                if hollow_head:
                    draw_circle(frame, head, 21, color, filled=False, thickness=6)
                else:
                    draw_circle(frame, head, 21, color, filled=True)
                draw_curve(frame, (head[0] + 20 * facing, cy - 20), (cx - 25 * facing, cy - 28), hip, color, 11)
                draw_curve(frame, hip, (cx + 50 * facing, cy - 30), foot, color, 10)
                draw_limb(frame, (cx - 20 * facing, cy - 22), (cx - 10 * facing, cy - 6), color, 9)
                return

            # حساب الانحناء والوضعية حسب الحالة
            is_air = state == "jump"
            crouch = 24 if state == "crouch" else (14 + int(np.sin(t * 8) * 5) if not is_air else 0)
            lean = int((18 + action_amt * 35) * facing)

            hip = (cx - 5 * facing, cy - 88 + crouch)
            spine = (cx + lean * 0.4 - 6 * facing, cy - 128 + crouch)
            neck = (cx + lean, cy - 162 + crouch)
            head = (cx + int(lean * 1.25), cy - 194 + crouch)

            if hollow_head:
                draw_circle(frame, head, 23, color, filled=False, thickness=7)
            else:
                draw_circle(frame, head, 23, color, filled=True)

            draw_curve(frame, neck, spine, hip, color, 11)

            # حركة الساقين حسب الحالة (قفز، ركض، أو ركلة)
            if is_air:
                # ركبتان مثنيتان بواقعية أثناء الطيران في الهواء
                draw_curve(frame, hip, (cx + 35 * facing, cy - 75), (cx + 15 * facing, cy - 35), color, 10)
                draw_curve(frame, hip, (cx - 25 * facing, cy - 60), (cx - 45 * facing, cy - 25), color, 10)
            else:
                walk_phase = cx * 0.08 * facing
                walk_amp = max(0.0, 1.0 - action_amt * 1.5)
                s1 = np.sin(walk_phase) * 30 * walk_amp
                l1 = max(0.0, np.cos(walk_phase)) * 20 * walk_amp
                draw_curve(frame, hip, (cx - 26 * facing + s1 * 0.5, cy - 46 + crouch // 2 - l1 * 0.5), (cx - 40 * facing + s1, cy - l1), color, 10)

                s2 = np.sin(walk_phase + np.pi) * 30 * walk_amp
                l2 = max(0.0, np.cos(walk_phase + np.pi)) * 20 * walk_amp
                sk2 = (cx + 22 * facing + s2 * 0.5, cy - 46 + crouch // 2 - l2 * 0.5)
                sf2 = (cx + 34 * facing + s2, cy - l2)
                if state == "kick":
                    ck2 = (lerp(sk2[0], cx + 65 * facing, action_amt), lerp(sk2[1], cy - 120, action_amt))
                    cf2 = (lerp(sf2[0], cx + 135 * facing, action_amt), lerp(sf2[1], cy - 140, action_amt))
                    draw_curve(frame, hip, ck2, cf2, color, 10)
                else:
                    draw_curve(frame, hip, sk2, sf2, color, 10)

            # الذراعان
            sh = (neck[0], neck[1] + 8)
            draw_curve(frame, sh, (sh[0] - 25 * facing, sh[1] + 20), (sh[0] - 10 * facing, sh[1] - 8), color, 9)

            ge = (sh[0] + 20 * facing, sh[1] + 20)
            gh = (sh[0] + 48 * facing, sh[1] - 5)
            if state == "punch":
                ce = (lerp(ge[0], sh[0] + 65 * facing, action_amt), lerp(ge[1], sh[1] - 10, action_amt))
                ch = (lerp(gh[0], sh[0] + 135 * facing, action_amt), lerp(gh[1], sh[1] - 8, action_amt))
                draw_curve(frame, sh, ce, ch, color, 9)
            else:
                draw_curve(frame, sh, ge, gh, color, 9)

        # شرارات التفاعل
        sparks = []
        for hit_t, hx, hy, col in (
            (2.6, 440, PLAT_Y - 120, (0, 220, 255)),     # اصطدام فوق المنصة
            (4.3, WALL_LEFT + 15, 620, (255, 80, 80)),   # ارتطام البرتقالي بالجدار الأيسر!
            (8.6, 450, GROUND_Y - 130, (255, 160, 30)),  # الضربة القاضية النهائية!
        ):
            for _ in range(45):
                ang = random.uniform(0, 2 * np.pi)
                spd = random.uniform(250, 1100)
                sparks.append({
                    "t0": hit_t, "x": hx, "y": hy,
                    "vx": np.cos(ang) * spd, "vy": np.sin(ang) * spd,
                    "col": col, "size": random.randint(6, 14)
                })
        def make_frame(t):
            shake_x, shake_y = 0, 0
            flash = 0.0

            # اهتزاز عند الارتطامات المنطقية الثلاثة (2.6، 4.3، 8.6)
            for hit_t in (2.6, 4.3, 8.6):
                dt = t - hit_t
                if 0 <= dt < 0.3:
                    inten = (1 - dt / 0.3) ** 2
                    flash = max(flash, inten * 0.6)
                    shake_x += int(random.uniform(-22, 22) * inten)
                    shake_y += int(random.uniform(-22, 22) * inten)

            frame = BASE_BG.copy()
            if flash > 0.01:
                tint = np.array((int(80 * flash), int(40 * flash), int(20 * flash)), dtype=np.uint8)
                frame = np.clip(frame.astype(np.int16) + tint, 0, 255).astype(np.uint8)

            # رسم البيئة المنطقية: الأرضية + الجدران الجانبية + المنصة المعلقة
            gy = GROUND_Y + shake_y
            frame[gy : gy + 6, :] = (120, 150, 200)
            frame[gy + 6 : HEIGHT - 110, :] = (18, 22, 34)

            # الجدران الجانبية للساحة
            frame[150:gy, WALL_LEFT - 12 + shake_x : WALL_LEFT + shake_x] = (60, 75, 110)
            frame[150:gy, WALL_RIGHT + shake_x : WALL_RIGHT + 12 + shake_x] = (60, 75, 110)

            # المنصة العالية (يمين الشاشة)
            py = PLAT_Y + shake_y
            frame[py : py + 16, PLAT_X1 + shake_x : PLAT_X2 + shake_x] = (0, 180, 230)
            frame[py + 16 : py + 24, PLAT_X1 + shake_x : PLAT_X2 + shake_x] = (30, 50, 80)

            # ==========================================
            # إخراج القصة المنطقية (حركة الشخصيتين)
            # ==========================================
            p1_x, p1_y, p1_face, p1_state, p1_amt = 160, GROUND_Y, 1, "idle", 0.0
            p2_x, p2_y, p2_face, p2_state, p2_amt = 500, PLAT_Y, -1, "idle", 0.0

            # الفصل 1 (0 -> 2.4): البرتقالي يركض ثم يقفز فوق المنصة ليواجه الأزرق
            if t < 1.2:
                prog = smoothstep(t / 1.2)
                p1_x = lerp(140, 280, prog)
            elif 1.2 <= t < 2.2:
                prog = (t - 1.2) / 1.0
                p1_x = lerp(280, 420, smoothstep(prog))
                # مسار قفز قطعي (Parabola) فوق المنصة!
                base_y = lerp(GROUND_Y, PLAT_Y, smoothstep(prog))
                p1_y = base_y - np.sin(prog * np.pi) * 160
                p1_state = "jump"
            elif 2.2 <= t < 3.4:
                # اشتباك فوق المنصة: البرتقالي يلكم، الأزرق يصد ويرد بركلة!
                p1_x, p1_y = 420, PLAT_Y
                p2_x, p2_y = 510, PLAT_Y
                if t < 2.6:
                    p1_state, p1_amt = "punch", get_pulse(t, 2.45, 0.2)
                else:
                    p2_state, p2_amt = "kick", get_pulse(t, 2.6, 0.2)

            # الفصل 2 (3.4 -> 6.2): قذف البرتقالي في الهواء ليصطدم بالجدار الأيسر ويسقط!
            if 3.4 <= t < 4.3:
                prog = (t - 3.4) / 0.9
                p1_x = lerp(420, WALL_LEFT + 35, prog)
                p1_y = lerp(PLAT_Y, 620, prog) - np.sin(prog * np.pi) * 90
                p1_state = "jump"
                p2_x, p2_y = 510, PLAT_Y
            elif 4.3 <= t < 5.0:
                # السقوط بعد الارتطام بالجدار
                prog = smoothstep((t - 4.3) / 0.7)
                p1_x = WALL_LEFT + 45
                p1_y = lerp(620, GROUND_Y, prog)
                p1_state = "jump"
                # الأزرق يقفز من المنصة للأرضية
                p2_x = lerp(510, 480, prog)
                p2_y = lerp(PLAT_Y, GROUND_Y, prog)
                p2_state = "jump"
            elif 5.0 <= t < 6.4:
                # البرتقالي ممدد على الأرض ثم ينهض ببطء
                p1_x, p1_y = WALL_LEFT + 60, GROUND_Y
                p1_state = "fallen" if t < 5.8 else "crouch"
                p2_x, p2_y = 480, GROUND_Y

            # الفصل 3 (6.4 -> 11.0): البرتقالي يشحن طاقته، يندفع بسرعة البرق، ويوجه الضربة القاضية!
            if 6.4 <= t < 7.6:
                # وضعية انحناء وشحن الطاقة
                p1_x, p1_y, p1_state = WALL_LEFT + 60, GROUND_Y, "crouch"
                p2_x, p2_y = 480, GROUND_Y
                # رسم حلقات طاقة حول البرتقالي
                r_aura = int(30 + 60 * abs(np.sin(t * 15)))
                draw_circle(frame, (p1_x, p1_y - 100), r_aura, (255, 140, 20), filled=False, thickness=5)
            elif 7.6 <= t < 8.6:
                # اندفاع خاطف عبر الساحة!
                prog = smoothstep((t - 7.6) / 1.0)
                p1_x = lerp(WALL_LEFT + 60, 410, prog)
                p1_y = GROUND_Y - np.sin(prog * np.pi) * 60
                p1_state = "punch" if t > 8.2 else "jump"
                p1_amt = get_pulse(t, 8.6, 0.3)
                p2_x, p2_y = 480, GROUND_Y
            elif t >= 8.6:
                # الضربة القاضية وقذف الأزرق نحو الجدار الأيمن!
                prog = smoothstep((t - 8.6) / 1.2)
                p1_x, p1_y = 410, GROUND_Y
                p1_state, p1_amt = "punch", get_pulse(t, 8.6, 0.3)
                p2_x = lerp(480, WALL_RIGHT - 40, prog)
                p2_y = GROUND_Y - np.sin(prog * np.pi) * 140
                p2_state = "fallen" if prog > 0.7 else "jump"

            # رسم الشخصيتين
            draw_story_fighter(frame, p1_x + shake_x, p1_y + shake_y, (255, 130, 20), p1_face, p1_state, p1_amt, True, t)
            draw_story_fighter(frame, p2_x + shake_x, p2_y + shake_y, (0, 200, 255), p2_face, p2_state, p2_amt, False, t)

            # رسم الشرارات عند نقاط التصادم المنطقية
            for sp in sparks:
                dt = t - sp["t0"]
                if 0 <= dt < 0.8:
                    sx = int(sp["x"] + sp["vx"] * dt + shake_x)
                    sy = int(sp["y"] + sp["vy"] * dt + 500 * (dt**2) + shake_y)
                    sz = max(2, int(sp["size"] * (1 - dt / 0.8)))
                    x1, y1 = max(0, sx), max(0, sy)
                    x2, y2 = min(WIDTH, sx + sz), min(HEIGHT, sy + sz)
                    if x1 < x2 and y1 < y2:
                        frame[y1:y2, x1:x2] = sp["col"]

            # تتبع الكاميرا الذكي حسب أحداث القصة!
            cam_zoom = 1.0
            cam_fx, cam_fy = WIDTH // 2, GROUND_Y - 150
            if 1.8 <= t <= 3.3:
                # تقريب الكاميرا فوق المنصة العالية
                cam_zoom, cam_fx, cam_fy = 1.3, 460, PLAT_Y - 90
            elif 4.1 <= t <= 6.2:
                # تتبع سقوط البرتقالي عند الجدار الأيسر
                cam_zoom, cam_fx, cam_fy = 1.25, 220, GROUND_Y - 120
            elif 6.5 <= t <= 7.5:
                # تقريب درامي على البرتقالي وهو يشحن غضبه!
                cam_zoom, cam_fx, cam_fy = 1.45, p1_x + 40, GROUND_Y - 110
            elif 8.4 <= t <= 9.8:
                # تقريب على الضربة القاضية
                cam_zoom, cam_fx, cam_fy = 1.28, 480, GROUND_Y - 120

            frame = apply_camera(frame, cam_zoom, cam_fx, cam_fy)
            frame[:110, :] = (0, 0, 0)
            frame[HEIGHT - 110 :, :] = (0, 0, 0)
            return frame

        def make_sound(t):
            notes = np.array((196.0, 233.1, 261.6, 293.7, 261.6, 233.1, 349.2, 293.7))
            step_idx = np.asarray(t * 6, dtype=int) % len(notes)
            synth = 0.08 * np.sign(np.sin(2 * np.pi * notes[step_idx] * t)) * np.exp(-3 * ((t * 6) % 1))
            kick = 0.18 * np.sin(2 * np.pi * 100 * np.exp(-12 * ((t * 3) % 1)) * ((t * 3) % 1))

            boom = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            for hit_t in (2.6, 4.3, 8.6):
                dt = t - hit_t
                mask = (dt >= 0) & (dt < 0.65)
                sub = np.sin(2 * np.pi * 120 * np.exp(-4 * np.maximum(0, dt)) * np.maximum(0, dt))
                blast = 0.5 * noise * np.exp(-6 * np.maximum(0, dt))
                boom += np.where(mask, 0.85 * (0.7 * sub + blast) * np.exp(-3 * np.maximum(0, dt)), 0.0)

            wave = np.clip(synth + kick + boom, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array((wave, wave))
            return np.column_stack((wave, wave))

        import base64

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "story_anime_battle.mp4"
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

        st.success("تم إنتاج المشهد القصصي المنطقي بنجاح!")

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
            label="📥 تحميل الفيديو القصصي (MP4)",
            data=video_bytes,
            file_name="story_anime_battle.mp4",
            mime="video/mp4",
        )
