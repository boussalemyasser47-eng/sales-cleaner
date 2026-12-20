import random
from moviepy import AudioClip, VideoClip
import numpy as np
import streamlit as st

st.title("🔥 معركة ستيك فيجر أكشن بأسلوب Alan Becker")

if st.button("أنشئ معركة Stick Figure الآن ⚡"):
    with st.spinner("جاري تحريك الشقلبات والضربات المتسارعة..."):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 8
        FPS = 30
        GROUND_Y = 950

        # إيقاع ضربات متسارع (يبدأ بطيئاً ثم يتسارع مثل Rush E!)
        impacts = (1.4, 2.6, 3.6, 4.4, 5.0, 5.5, 5.9, 6.2, 6.5, 7.1)
        palette = (
            (255, 110, 20),   # برتقالي (لون The Second Coming)
            (0, 220, 255),    # أزرق سماوي
            (50, 255, 100),   # أخضر نيون
            (255, 230, 50),   # أصفر ساطع
        )

        y_grad = np.reshape(np.linspace(0, 1, HEIGHT), (HEIGHT, 1, 1))
        grad_col = (
            y_grad * np.array((15, 18, 28)) + (1 - y_grad) * np.array((30, 35, 52))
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

        # شرارات ومكعبات صغيرة تتطاير عند الاصطدام
        particles = []
        for idx, imp_time in enumerate(impacts):
            cx = WIDTH // 2 + random.randint(-40, 40)
            cy = GROUND_Y - 140
            count = 65 if idx == len(impacts) - 1 else 25
            for _ in range(count):
                angle = random.uniform(0, 2 * np.pi)
                speed = random.uniform(350, 1400)
                particles.append({
                    "t0": imp_time,
                    "cx": cx,
                    "cy": cy,
                    "vx": np.cos(angle) * speed,
                    "vy": np.sin(angle) * speed,
                    "size": random.randint(7, 16),
                    "color": random.choice(palette),
                })

        # دالة رسم منحنى مرن ناعم (Bezier Curve) بدل الخطوط الجامدة
        def draw_curve(frame, p0, p1, p2, color, thickness=11):
            ts = np.linspace(0, 1, 28)
            r = thickness // 2
            for t_val in ts:
                # معادلة منحنى بيزيير التربيعي لانحناء الأطراف والظهر بمرونة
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

        # رسم شخصية Stick Figure مرنة بأسلوب Alan Becker مع أثر الحركة (Motion Trail)
        def draw_becker_fighter(frame, cx, cy, color, facing=1, punch=0.0, kick=0.0, flip_angle=0.0, hollow_head=True, t=0.0):
            # رسم 3 أطياف خلفية شفافة (Motion Blur / Smear) لإعطاء نعومة فائقة أثناء الحركة
            ghost_steps = ((0.03, 0.25), (0.015, 0.5)) if (punch > 0.2 or kick > 0.2 or abs(flip_angle) > 0.1) else ()
            layers = [(ghost_steps[0][0], tuple(int(c * 0.25) for c in color)),
                      (ghost_steps[1][0], tuple(int(c * 0.5) for c in color)),
                      (0.0, color)] if ghost_steps else [(0.0, color)]

            for dt_lag, layer_col in layers:
                t_eff = max(0.0, t - dt_lag)
                cx_eff = cx - int(dt_lag * 350 * facing * max(punch, kick))
                ang_eff = max(0.0, flip_angle - dt_lag * 10.0) if abs(flip_angle) > 0.01 else 0.0

                pivot = (cx_eff, cy - 105)
                def tr(pt):
                    return rotate_pt(pt, pivot, ang_eff) if abs(ang_eff) > 0.01 else pt

                # وضعية استعداد قتالية ديناميكية (انحناء مستمر بدل الوقوف المتخشب)
                idle_bounce = np.sin(t_eff * 9.0) * 8
                attack_drive = max(punch, kick)
                stance_crouch = 18 + int(idle_bounce) + int(attack_drive * 12)
                lean = int((22 + attack_drive * 38) * facing)

                hip = tr((cx_eff - 6 * facing, cy - 88 + stance_crouch))
                spine_mid = tr((cx_eff + lean * 0.4 - 8 * facing, cy - 128 + stance_crouch))
                neck = tr((cx_eff + lean, cy - 162 + stance_crouch))
                head = tr((cx_eff + int(lean * 1.25), cy - 194 + stance_crouch))

                # 1. الرأس
                if hollow_head:
                    draw_circle(frame, head, 23, layer_col, filled=False, thickness=7)
                else:
                    draw_circle(frame, head, 23, layer_col, filled=True)

                # 2. العمود الفقري المنحني بمرونة (Bezier Curve)
                draw_curve(frame, neck, spine_mid, hip, layer_col, 11)

                # 3. الساق الخلفية (مثنية بمرونة في وضعية قتال)
                walk_phase = cx_eff * 0.09 * facing
                walk_amp = max(0.0, 1.0 - attack_drive * 1.5)
                s1 = np.sin(walk_phase) * 32 * walk_amp
                l1 = max(0.0, np.cos(walk_phase)) * 24 * walk_amp

                k1 = tr((cx_eff - 28 * facing + s1 * 0.6, cy - 46 + stance_crouch // 2 - l1 * 0.6))
                f1 = tr((cx_eff - 42 * facing + s1, cy - l1))
                draw_curve(frame, hip, k1, f1, layer_col, 10)

                # 4. الساق الأمامية (منحنية في الوقفة ثم تمتد بركلة قوسية ناعمة)
                s2 = np.sin(walk_phase + np.pi) * 32 * walk_amp
                l2 = max(0.0, np.cos(walk_phase + np.pi)) * 24 * walk_amp
                sk2 = (cx_eff + 24 * facing + s2 * 0.6, cy - 46 + stance_crouch // 2 - l2 * 0.6)
                sf2 = (cx_eff + 36 * facing + s2, cy - l2)

                kk2 = (cx_eff + 65 * facing, cy - 125)
                kf2 = (cx_eff + 140 * facing, cy - 145)
                ck2 = tr((sk2[0] + (kk2[0] - sk2[0]) * kick, sk2[1] + (kk2[1] - sk2[1]) * kick))
                cf2 = tr((sf2[0] + (kf2[0] - sf2[0]) * kick, sf2[1] + (kf2[1] - sf2[1]) * kick))
                draw_curve(frame, hip, ck2, cf2, layer_col, 10)

                # 5. الذراع الخلفية (مرفوعة للدفاع بمرونة)
                sh = (neck[0], neck[1] + 8)
                be = tr((sh[0] - 28 * facing, sh[1] + 18 + int(idle_bounce * 0.5)))
                bh = tr((sh[0] - 12 * facing, sh[1] - 12 + int(idle_bounce * 0.5)))
                draw_curve(frame, sh, be, bh, layer_col, 9)

                # 6. الذراع الأمامية (قبضة جاهزة ثم اندفاع خاطف)
                ge = (sh[0] + 22 * facing, sh[1] + 22 - int(idle_bounce * 0.5))
                gh = (sh[0] + 52 * facing, sh[1] - 6 - int(idle_bounce * 0.5))
                pe = (sh[0] + 65 * facing, sh[1] - 10)
                ph = (sh[0] + 135 * facing, sh[1] - 8)

                ce = tr((ge[0] + (pe[0] - ge[0]) * punch, ge[1] + (pe[1] - ge[1]) * punch))
                ch = tr((gh[0] + (ph[0] - gh[0]) * punch, gh[1] + (ph[1] - gh[1]) * punch))
                draw_curve(frame, sh, ce, ch, layer_col, 9)


        # دالة تدوير نقطة حول مركز (لعمل الشقلبات الهوائية 360 درجة مثل Alan Becker)
        def rotate_pt(pt, center, angle_rad):
            ox, oy = center
            px, py = pt
            qx = ox + np.cos(angle_rad) * (px - ox) - np.sin(angle_rad) * (py - oy)
            qy = oy + np.sin(angle_rad) * (px - ox) + np.cos(angle_rad) * (py - oy)
            return (qx, qy)

        # رسم شخصية Stick Figure بأسلوب Alan Becker (رأس مفرغ + أطراف مرنة + شقلبة)
        def draw_becker_fighter(frame, cx, cy, color, facing=1, punch=0.0, kick=0.0, flip_angle=0.0, hollow_head=True, t=0.0):
            # مركز الدوران للشقلبات الهوائية
            pivot = (cx, cy - 110)

            def tr(pt):
                return rotate_pt(pt, pivot, flip_angle) if abs(flip_angle) > 0.01 else pt

            walk_phase = cx * 0.09 * facing
            walk_amp = max(0.0, 1.0 - max(punch, kick) * 1.5)
            bob = int(abs(np.sin(walk_phase)) * 7 * walk_amp)
            lean = int((max(punch, kick) * 32) * facing)

            hip = tr((cx, cy - 85 + bob))
            neck = tr((cx + lean, cy - 160 + bob))
            head = tr((cx + int(lean * 1.3), cy - 192 + bob))

            # 1. الرأس (مفرغ مثل The Second Coming أو مصمت مثل باقي الشخصيات)
            if hollow_head:
                draw_circle(frame, head, 23, color, filled=False, thickness=7)
            else:
                draw_circle(frame, head, 23, color, filled=True)

            # 2. الجذع المرن
            draw_limb(frame, neck, hip, color, 11)

            # 3. الساقان بحركة ركض سريعة أو ركلة طائرة
            s1 = np.sin(walk_phase) * 38 * walk_amp
            l1 = max(0.0, np.cos(walk_phase)) * 28 * walk_amp
            k1 = tr((cx - 10 * facing + s1 * 0.6, cy - 42 + bob - l1 * 0.6))
            f1 = tr((cx - 15 * facing + s1, cy - l1))
            draw_limb(frame, hip, k1, color, 10)
            draw_limb(frame, k1, f1, color, 9)

            s2 = np.sin(walk_phase + np.pi) * 38 * walk_amp
            l2 = max(0.0, np.cos(walk_phase + np.pi)) * 28 * walk_amp
            sk2 = (cx + 10 * facing + s2 * 0.6, cy - 42 + bob - l2 * 0.6)
            sf2 = (cx + 15 * facing + s2, cy - l2)

            kk2 = (cx + 55 * facing, cy - 105)
            kf2 = (cx + 128 * facing, cy - 135)
            ck2 = tr((sk2[0] + (kk2[0] - sk2[0]) * kick, sk2[1] + (kk2[1] - sk2[1]) * kick))
            cf2 = tr((sf2[0] + (kf2[0] - sf2[0]) * kick, sf2[1] + (kf2[1] - sf2[1]) * kick))
            draw_limb(frame, hip, ck2, color, 10)
            draw_limb(frame, ck2, cf2, color, 9)

            # 4. الذراعان بحركة قتالية سريعة
            sh = (neck[0], neck[1] + 10)
            be = tr((sh[0] - 25 * facing - s2 * 0.3, sh[1] + 24))
            bh = tr((sh[0] - 10 * facing - s2 * 0.5, sh[1] + 4))
            draw_limb(frame, sh, be, color, 9)
            draw_limb(frame, be, bh, color, 8)

            ge = (sh[0] + 18 * facing + s2 * 0.3, sh[1] + 26)
            gh = (sh[0] + 44 * facing + s2 * 0.5, sh[1] + 4)
            pe = (sh[0] + 58 * facing, sh[1] - 4)
            ph = (sh[0] + 122 * facing, sh[1] - 6)

            ce = tr((ge[0] + (pe[0] - ge[0]) * punch, ge[1] + (pe[1] - ge[1]) * punch))
            ch = tr((gh[0] + (ph[0] - gh[0]) * punch, gh[1] + (ph[1] - gh[1]) * punch))
            draw_limb(frame, sh, ce, color, 9)
            draw_limb(frame, ce, ch, color, 8)
        def make_frame(t):
            flash = 0.0
            shake_x, shake_y = 0, 0

            for idx, imp in enumerate(impacts):
                dt = t - imp
                if 0 <= dt < 0.25:
                    intensity = (1 - dt / 0.25) ** 2
                    flash = max(flash, intensity * 0.7)
                    amp = 30 if idx == len(impacts) - 1 else 14
                    shake_x += int(random.uniform(-amp, amp) * intensity)
                    shake_y += int(random.uniform(-amp, amp) * intensity)

            frame = BASE_BG.copy()
            if flash > 0.01:
                tint = np.array((int(90 * flash), int(50 * flash), int(20 * flash)), dtype=np.uint8)
                frame = np.clip(frame.astype(np.int16) + tint, 0, 255).astype(np.uint8)

            # أرضية الساحة + مكعبات طاقة عائمة (تذكرنا بعالم Animation vs. Minecraft)
            gy = GROUND_Y + shake_y
            if 0 <= gy < HEIGHT - 20:
                frame[gy : gy + 5, :] = (255, 140, 40)
                frame[gy + 5 : HEIGHT - 110, :] = (20, 24, 36)

            # رسم مكعبات طاقة في الخلفية تتفاعل مع الإيقاع
            for b_idx in range(4):
                bx = 120 + b_idx * 160 + shake_x // 2
                by = 320 + int(25 * np.sin(t * 4 + b_idx)) + shake_y // 2
                bs = 36
                frame[by : by + bs, bx : bx + bs] = (45, 55, 80)
                frame[by + 4 : by + bs - 4, bx + 4 : bx + bs - 4] = (255, 130, 30) if int(t * 5) % 4 == b_idx else (30, 38, 58)

            # حساب سلسلة الضربات المتسارعة (Combo)
            h_list = [get_hit(t, imp, span=0.2) for imp in impacts]
            p1_punch = max(h_list[0], h_list[2], h_list[4], h_list[6], h_list[8])
            p1_kick = max(h_list[1], h_list[9])
            p2_punch = max(h_list[3], h_list[7])
            p2_kick = h_list[5]

            # شقلبة هوائية كاملة (360 درجة) للبطل البرتقالي قبل الضربة القاضية!
            flip1 = 0.0
            jump1 = 0
            if 6.6 <= t <= 7.2:
                prog = smoothstep((t - 6.6) / 0.6)
                flip1 = prog * 2 * np.pi
                jump1 = int(np.sin(prog * np.pi) * 180)

            # حركة الاقتراب والاندفاع
            if t < 1.0:
                dist = 300 - 140 * smoothstep(t / 1.0)
            else:
                active_hit = max(h_list)
                dist = 160 - 95 * active_hit

            knockback = 230 * smoothstep((t - 7.1) / 0.7) if t > 7.1 else 0

            # البطل البرتقالي (رأس مفرغ مثل The Second Coming)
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

            # الخصم الأزرق (رأس مصمت مثل Blue)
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

            # موجة صدمة عند الضربة النهائية
            if 7.1 <= t <= 7.8:
                sr = int(30 + 360 * smoothstep((t - 7.1) / 0.7))
                draw_circle(frame, (WIDTH // 2, GROUND_Y - 130), sr, (255, 160, 40), filled=False, thickness=7)

            # تطاير المكعبات والشرارات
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

            frame[:110, :] = (0, 0, 0)
            frame[HEIGHT - 110 :, :] = (0, 0, 0)
            return frame

        def make_sound(t):
            # إيقاع موسيقي متسارع مع ضربات بيس عند كل لكمة
            freq = 110 + 30 * t
            beat = 0.12 * np.sin(2 * np.pi * freq * t) * (np.sin(2 * np.pi * (3 + t * 0.8) * t) > 0)
            boom = np.zeros_like(t, dtype=float)
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, size=np.shape(t))

            for idx, imp in enumerate(impacts):
                dt = t - imp
                dur = 0.7 if idx == len(impacts) - 1 else 0.35
                mask = (dt >= 0) & (dt < dur)
                sub = np.sin(2 * np.pi * 130 * np.exp(-5 * np.maximum(0, dt)) * np.maximum(0, dt))
                blast = 0.4 * noise * np.exp(-8 * np.maximum(0, dt))
                boom += np.where(mask, 0.75 * (0.7 * sub + blast) * np.exp(-4 * np.maximum(0, dt)), 0.0)

            wave = np.clip(beat + boom, -0.95, 0.95)
            if np.ndim(t) == 0:
                return np.array((wave, wave))
            return np.column_stack((wave, wave))

        import base64

        video = VideoClip(make_frame, duration=DURATION)
        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        final_video = video.with_audio(audio)

        output_file = "becker_action_2d.mp4"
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

        st.success("تم إنتاج معركة Stick Figure بأسلوب Alan Becker بنجاح!")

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
            label="📥 تحميل الفيديو (MP4)",
            data=video_bytes,
            file_name="becker_action_2d.mp4",
            mime="video/mp4",
        )
