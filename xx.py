import random
import numpy as np
import streamlit as st

try:
    # للإصدارات الحديثة (MoviePy 2.0+)
    from moviepy import ColorClip, CompositeVideoClip
    from moviepy.audio.AudioClip import AudioClip

    IS_V2 = True
except ImportError:
    # للإصدارات القديمة (MoviePy 1.x)
    from moviepy.editor import ColorClip, CompositeVideoClip
    from moviepy.audio.AudioClip import AudioClip

    IS_V2 = False

st.title("🎬 صانع الفيديو العشوائي")

if st.button("أنشئ فيديو عشوائي الآن"):
    with st.spinner("جاري توليد الفيديو... يرجى الانتظار بضع ثوانٍ"):
        WIDTH, HEIGHT = 720, 1280
        DURATION = 5
        FPS = 24

        bg_color = (
            random.randint(20, 100),
            random.randint(20, 100),
            random.randint(50, 150),
        )
        background = ColorClip(
            size=(WIDTH, HEIGHT), color=bg_color, duration=DURATION
        )

        clips = [background]
        for _ in range(15):
            box_size = random.randint(40, 120)
            box_color = (
                random.randint(100, 255),
                random.randint(100, 255),
                random.randint(100, 255),
            )
            start_x = random.randint(0, WIDTH - box_size)
            start_y = random.randint(0, HEIGHT - box_size)
            speed_x = random.randint(-200, 200)
            speed_y = random.randint(-200, 200)

            box = ColorClip(
                size=(box_size, box_size), color=box_color, duration=DURATION
            )
            pos_func = lambda t, sx=start_x, sy=start_y, vx=speed_x, vy=speed_y: (
                sx + vx * t,
                sy + vy * t,
            )

            box = (
                box.with_position(pos_func)
                if IS_V2
                else box.set_position(pos_func)
            )
            clips.append(box)

        freq = random.randint(220, 660)

        def make_sound(t):
            return np.sin(
                2 * np.pi * freq * t * (1 + 0.5 * np.sin(2 * np.pi * 2 * t))
            )

        audio = AudioClip(make_sound, duration=DURATION, fps=44100)
        video = CompositeVideoClip(clips)
        final_video = (
            video.with_audio(audio) if IS_V2 else video.set_audio(audio)
        )

        output_file = "random_result.mp4"
        final_video.write_videofile(
            output_file, fps=FPS, codec="libx264", audio_codec="aac"
        )

        st.success("تم إنشاء الفيديو بنجاح!")
        st.video(output_file)

        with open(output_file, "rb") as file:
            st.download_button(
                label="تحميل الفيديو (MP4)",
                data=file,
                file_name="random_video.mp4",
                mime="video/mp4",
            )

