import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("🏗️ كوميديا الستيك فيجر (انهيار موقع البناء!)")

if st.button("أنشئ المشهد الكوميدي الآن 😂"):
    with st.spinner("جاري بناء البرج وتجهيز الكارثة الفيزيائية..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 9
        FPS = 30
        GROUND_Y = 1000

        y_grad = np.reshape(np.linspace(0, 1, HEIGHT), (HEIGHT, 1, 1))
        grad_col = (
            y_grad * np.array((235, 240, 248)) + (1 - y_grad) * np.array((205, 215, 230))
        ).astype(np.uint8)
        BASE_BG = np.repeat(grad_col, WIDTH, axis=1)

        def smoothstep(x):
            x = np.clip(x, 0.0, 1.0)
            return x * x * (3.0 - 2.0 * x)

        def lerp(a, b, t):
            return a + (b - a) * np.clip(t, 0.0, 1.0)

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

        def draw_curve(frame, p0, p1, p2, color, thickness=10):
            ts = np.linspace(0, 1, 22)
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

        def rotate_pt(pt, center, angle_rad):
            ox, oy = center
            px, py = pt
            qx = ox + np.cos(angle_rad) * (px - ox) - np.sin(angle_rad) * (py - oy)
            qy = oy + np.sin(angle_rad) * (px - ox) + np.cos(angle_rad) * (py - oy)
            return (qx, qy)
        # رسم عامل ستيك فيجر بوضعيات كوميدية (يحمل مكعب، يلوّح بالذعر، أو يطير في الهواء!)
        def draw_worker(frame, cx, cy, color, facing=1, mode="idle", spin=0.0, hollow=False, t=0.0):
            cx, cy = int(cx), int(cy)
            pivot = (cx, cy - 90)

            def tr(pt):
                return rotate_pt(pt, pivot, spin) if abs(spin) > 0.01 else pt

            # وضعية الذعر (يرفع يديه للأعلى ويقفز من الرعب!)
            panic_jump = int(abs(np.sin(t * 22)) * 18) if mode == "panic" else 0
            cy_eff = cy - panic_jump

            hip = tr((cx, cy_eff - 75))
            neck = tr((cx + (12 * facing if mode == "push" else 0), cy_eff - 140))
            head = tr((cx + (18 * facing if mode == "push" else 0), cy_eff - 168))

            # الرأس + خوذة عامل بناء صفراء صغيرة!
            if hollow:
                draw_circle(frame, head, 20, color, filled=False, thickness=6)
            else:
                draw_circle(frame, head, 20, color, filled=True)
            # خوذة الأمان
            helm_p1 = tr((head[0] - 22, head[1] - 14))
            helm_p2 = tr((head[0] + 22, head[1] - 14))
            draw_limb(frame, helm_p1, helm_p2, (255, 200, 0), 10)

            # الجذع
            draw_curve(frame, neck, ((neck[0] + hip[0]) // 2, (neck[1] + hip[1]) // 2), hip, color, 10)

            # الساقان
            if mode == "flying":
                # أطراف متطايرة بفوضى في الهواء
                draw_curve(frame, hip, tr((cx - 35, cy_eff - 55)), tr((cx - 60, cy_eff - 85)), color, 9)
                draw_curve(frame, hip, tr((cx + 35, cy_eff - 45)), tr((cx + 65, cy_eff - 20)), color, 9)
            elif mode == "run":
                ph = t * 18
                s1 = np.sin(ph) * 32
                s2 = np.sin(ph + np.pi) * 32
                draw_curve(frame, hip, tr((cx + s1 * 0.5, cy_eff - 38)), tr((cx + s1, cy_eff)), color, 9)
                draw_curve(frame, hip, tr((cx + s2 * 0.5, cy_eff - 38)), tr((cx + s2, cy_eff)), color, 9)
            else:
                draw_curve(frame, hip, tr((cx - 20, cy_eff - 38)), tr((cx - 25, cy_eff)), color, 9)
                draw_curve(frame, hip, tr((cx + 20, cy_eff - 38)), tr((cx + 25, cy_eff)), color, 9)

            # الذراعان حسب الحالة
            sh = (neck[0], neck[1] + 8)
            if mode == "panic" or mode == "flying":
                # ذراعان مرفوعتان للأعلى في حالة ذعر!
                wave = int(np.sin(t * 25) * 15)
                draw_curve(frame, sh, tr((sh[0] - 25, sh[1] - 25)), tr((sh[0] - 35 + wave, sh[1] - 55)), color, 8)
                draw_curve(frame, sh, tr((sh[0] + 25, sh[1] - 25)), tr((sh[0] + 35 - wave, sh[1] - 55)), color, 8)
            elif mode == "carry":
                # يحمل مكعباً فوق رأسه
                draw_curve(frame, sh, tr((sh[0] - 25, sh[1] - 20)), tr((sh[0] - 20, sh[1] - 52)), color, 8)
                draw_curve(frame, sh, tr((sh[0] + 25, sh[1] - 20)), tr((sh[0] + 20, sh[1] - 52)), color, 8)
            elif mode == "push":
                # يدفع البرج بقوة
                draw_curve(frame, sh, tr((sh[0] + 35 * facing, sh[1] - 5)), tr((sh[0] + 70 * facing, sh[1] - 10)), color, 9)
                draw_curve(frame, sh, tr((sh[0] + 30 * facing, sh[1] + 10)), tr((sh[0] + 65 * facing, sh[1] + 5)), color, 9)
            else:
                draw_curve(frame, sh, tr((sh[0] - 22, sh[1] + 22)), tr((sh[0] - 26, sh[1] + 45)), color, 8)
                draw_curve(frame, sh, tr((sh[0] + 22, sh[1] + 22)), tr((sh[0] + 26, sh[1] + 45)), color, 8)

        # تجهيز مكعبات البرج المنهار (7 مكعبات ملونة تتطاير بفيزياء الجاذبية عند الانهيار)
        tower_blocks = []
        block_colors = (
            (210, 140, 70),   # خشب
            (130, 140, 150),  # حجر
            (230, 80, 60),    # طوب أحمر
            (80, 190, 110),   # زمرد
            (240, 190, 50),   # ذهب
            (70, 170, 230),   # ألماس
        )
        for i in range(6):
            tower_blocks.append({
                "idx": i,
                "base_y": GROUND_Y - (i + 1) * 75,
                "color": block_colors[i],
                "vx": random.choice((-1, 1)) * random.uniform(220, 650),
                "vy": random.uniform(-650, -250),
            })
        def make_frame(t):
            shake_x, shake_y = 0, 0
            # اهتزاز الكاميرا عند اصطدام المكعبات بالأرض (من 4.5 إلى 6.2)
            if 4.5 <= t <= 6.2:
                inten = 1.0 - (t - 4.5) / 1.7
                shake_x = int(random.uniform(-20, 20) * inten)
                shake_y = int(random.uniform(-20, 20) * inten)

            frame = BASE_BG.copy()

            # أرضية موقع البناء (أسلوب خلفية Alan Becker البيضاء/الرمادية النظيفة)
            gy = GROUND_Y + shake_y
            frame[gy : gy + 6, :] = (60, 70, 85)
            frame[gy + 6 : HEIGHT - 100, :] = (185, 195, 210)

            bx_center = WIDTH // 2
            b_size = 75

            # ====================================================
            # تسلسل القصة الكوميدية (4 فصول قصيرة)
            # ====================================================
            # الفصل 1 (0 -> 2.8): العمال بنوا برجاً من 6 مكعبات، والبرتقالي يحمل المكعب السابع لوضعه في القمة!
            # الفصل 2 (2.8 -> 3.8): البرتقالي يضع المكعب السابع بقوة زائدة، فيبدأ البرج بالميلان والاهتزاز!
            # الفصل 3 (3.8 -> 4.5): لحظة توقف كوميدية! العمال يدركون الكارثة ويرفعون أيديهم بالذعر!
            # الفصل 4 (4.5 -> 9.0): الانهيار الكامل! المكعبات تسقط وتقذف العمال في الهواء في كل اتجاه!

            # 1. رسم البرج
            if t < 3.8:
                # البرج يميل تدريجياً بعد الثانية 2.8
                tilt = np.sin((t - 2.8) * 18) * 18 * smoothstep((t - 2.8) / 1.0) if t > 2.8 else 0
                for b in tower_blocks:
                    bx = int(bx_center - b_size // 2 + tilt * (b["idx"] * 0.25) + shake_x)
                    by = int(b["base_y"] + shake_y)
                    frame[by : by + b_size, bx : bx + b_size] = (40, 45, 55)
                    frame[by + 4 : by + b_size - 4, bx + 4 : bx + b_size - 4] = b["color"]
            elif 3.8 <= t < 4.5:
                # لحظة الصمت الكوميدي والبرج مائل بزاوية خطيرة!
                for b in tower_blocks:
                    bx = int(bx_center - b_size // 2 + (b["idx"] * 14))
                    by = int(b["base_y"] + b["idx"] * 3)
                    frame[by : by + b_size, bx : bx + b_size] = (40, 45, 55)
                    frame[by + 4 : by + b_size - 4, bx + 4 : bx + b_size - 4] = b["color"]
            else:
                # انهيار البرج وتطاير المكعبات بالجاذبية!
                dt = t - 4.5
                for b in tower_blocks:
                    bx = int(bx_center - b_size // 2 + b["vx"] * dt + shake_x)
                    by = int(min(GROUND_Y - b_size, b["base_y"] + b["vy"] * dt + 850 * (dt**2)) + shake_y)
                    x1, x2 = max(0, bx), min(WIDTH, bx + b_size)
                    y1, y2 = max(0, by), min(HEIGHT, by + b_size)
                    if x1 < x2 and y1 < y2:
                        frame[y1:y2, x1:x2] = (40, 45, 55)
                        if x1 + 4 < x2 - 4 and y1 + 4 < y2 - 4:
                            frame[y1 + 4 : y2 - 4, x1 + 4 : x2 - 4] = b["color"]

            # 2. رسم العمال وتفاعلاتهم الكوميدية
            # العامل الأزرق (يسار البرج)
            if t < 3.8:
                draw_worker(frame, 230, GROUND_Y, (0, 150, 230), 1, "push", t=t)
            elif t < 4.5:
                draw_worker(frame, 220, GROUND_Y, (0, 150, 230), 1, "panic", t=t)
            else:
                dt = t - 4.5
                fx = 220 - 260 * dt
                fy = min(GROUND_Y, GROUND_Y - 520 * dt + 750 * (dt**2))
                draw_worker(frame, fx, fy, (0, 150, 230), 1, "flying" if fy < GROUND_Y else "idle", spin=-dt * 12 if fy < GROUND_Y else 0, t=t)

            # العامل الأخضر (يمين البرج)
            if t < 3.8:
                draw_worker(frame, 490, GROUND_Y, (40, 190, 90), -1, "idle", t=t)
            elif t < 4.5:
                draw_worker(frame, 510, GROUND_Y, (40, 190, 90), -1, "panic", t=t)
            else:
                dt = t - 4.5
                fx = 510 + 280 * dt
                fy = min(GROUND_Y, GROUND_Y - 600 * dt + 750 * (dt**2))
                draw_worker(frame, fx, fy, (40, 190, 90), -1, "flying" if fy < GROUND_Y else "idle", spin=dt * 14 if fy < GROUND_Y else 0, t=t)

            # العامل البرتقالي (المتسبب في الكارثة فوق البرج!)
            top_y = GROUND_Y - 6 * b_size
            if t < 2.8:
                # يركض ويقفز لوضع المكعب السابع في القمة
                prog = smoothstep(t / 2.8)
                ox = lerp(120, bx_center, prog)
                oy = lerp(GROUND_Y, top_y, prog) - np.sin(prog * np.pi) * 120
                draw_worker(frame, ox, oy, (255, 120, 20), 1, "carry", hollow=True, t=t)
                # المكعب السابع المحمول فوق رأسه
                cbx, cby = int(ox - 30), int(oy - 235)
                if 0 <= cby < HEIGHT - 60 and 0 <= cbx < WIDTH - 60:
                    frame[cby : cby + 60, cbx : cbx + 60] = (255, 90, 30)
            elif t < 4.5:
                # يقف فوق قمة البرج المائل في حالة ذعر شديد!
                draw_worker(frame, bx_center + 40, top_y, (255, 120, 20), 1, "panic", hollow=True, t=t)
            else:
                # يطير عالياً في السماء ثم يسقط فوق كومة الأنقاض!
                dt = t - 4.5
                ox = bx_center + 40 - 60 * dt
                oy = min(GROUND_Y - 75, top_y - 450 * dt + 700 * (dt**2))
                draw_worker(frame, ox, oy, (255, 120, 20), 1, "flying" if oy < GROUND_Y - 80 else "idle", spin=-dt * 16 if oy < GROUND_Y - 80 else 0, hollow=True, t=t)

            # علامات تعجب حمراء (!) تظهر فوق رؤوس العمال في لحظة الذعر (3.8 -> 4.5)
            if 3.8 <= t <= 4.5:
                for wx, wy in ((220, GROUND_Y - 220), (510, GROUND_Y - 220), (bx_center + 40, top_y - 220)):
                    draw_limb(frame, (wx, wy - 45), (wx, wy - 15), (255, 40, 40), 10)
                    draw_circle(frame, (wx, wy - 3), 6, (255, 40, 40), filled=True)

            # أشرطة سينمائية
            frame[:100, :] = (0, 0, 0)
            frame[HEIGHT - 100 :, :] = (0, 0, 0)
            return frame

        def make_sound(t):
            # موسيقى مرحة (Note Block Style) تتوقف فجأة في لحظة الذعر (3.8 -> 4.5) ثم صوت انهيار!
            notes = np.array((523.2, 659.2, 783.9, 659.2, 587.3, 698.4, 880.0, 783.9))
            step = np.asarray(t * 7, dtype=int) % len(notes)
            # إيقاف الموسيقى فجأة عند لحظة الذعر لتعزيز الكوميديا!
            is_silent_pause = (t >= 3.8) & (t < 4.5)
            melody = np.where(
                (t < 3.8),
                0.12 * np.sin(2 * np.pi * notes[step] * t) * np.exp(-5 * ((t * 7) % 1)),
                0.0
            )

            # صوت صفير سقوط كوميدي (Slide Whistle Down) عند الانهيار
            crash = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            dt_crash = t - 4.5
            mask_c = (dt_crash >= 0) & (dt_crash < 1.8)
            whistle_freq = 900 * np.exp(-1.5 * np.maximum(0, dt_crash))
            whistle = 0.2 * np.sin(2 * np.pi * whistle_freq * np.maximum(0, dt_crash))
            rumble = 0.5 * noise * np.exp(-2.5 * np.maximum(0, dt_crash))
            crash = np.where(mask_c, whistle + rumble, 0.0)

            wave = np.clip(melody + crash, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array((wave, wave))
            return np.column_stack((wave, wave))

        import base64

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "workers_comedy.mp4"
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

        st.success("تم إنتاج المشهد الكوميدي بنجاح!")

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
            label="📥 تحميل الفيديو الكوميدي (MP4)",
            data=video_bytes,
            file_name="workers_comedy.mp4",
            mime="video/mp4",
        )
