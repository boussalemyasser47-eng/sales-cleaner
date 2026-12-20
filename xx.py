import random
from moviepy import ColorClip, CompositeVideoClip, TextClip
from moviepy.audio.AudioClip import AudioClip
import numpy as np

# 1. إعدادات الفيديو الأساسية
WIDTH, HEIGHT = 720, 1280  # مقاس فيديو طولي (Shorts/Reels)
DURATION = 5  # مدة الفيديو بالثواني
FPS = 24  # عدد الإطارات في الثانية

# 2. إنشاء خلفية بلون عشوائي
bg_color = (
    random.randint(20, 100),
    random.randint(20, 100),
    random.randint(50, 150),
)
background = ColorClip(
    size=(WIDTH, HEIGHT), color=bg_color, duration=DURATION
)

# 3. إنشاء مربعات ملونة تتحرك عشوائياً في الشاشة
clips = [background]
for i in range(15):  # 15 شكل عشوائي
    box_size = random.randint(40, 120)
    box_color = (
        random.randint(100, 255),
        random.randint(100, 255),
        random.randint(100, 255),
    )

    # نقطة البداية والسرعة العشوائية
    start_x = random.randint(0, WIDTH - box_size)
    start_y = random.randint(0, HEIGHT - box_size)
    speed_x = random.randint(-200, 200)
    speed_y = random.randint(-200, 200)

    box = ColorClip(
        size=(box_size, box_size), color=box_color, duration=DURATION
    )
    # تحريك المربع مع مرور الوقت (t)
    box = box.with_position(
        lambda t, sx=start_x, sy=start_y, vx=speed_x, vy=speed_y: (
            sx + vx * t,
            sy + vy * t,
        )
    )
    clips.append(box)

# 4. توليد صوت إلكتروني عشوائي (موجة صوتية برمجية)
freq = random.randint(220, 660)  # تردد نغمة عشوائي


def make_sound(t):
    # توليد نغمة تتغير سرعتها مع الوقت
    return np.sin(2 * np.pi * freq * t * (1 + 0.5 * np.sin(2 * np.pi * 2 * t)))


audio = AudioClip(make_sound, duration=DURATION, fps=44100)

# 5. دمج العناصر وتصدير الفيديو النهائي
final_video = CompositeVideoClip(clips).with_audio(audio)
final_video.write_videofile("random_result.mp4", fps=FPS, codec="libx264")

print("تم إنشاء الفيديو بنجاح باسم random_result.mp4!")
