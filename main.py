
import os
import random
from pathlib import Path
from google import genai
from google.genai import types
from PIL import Image, ImageDraw
import numpy as np
from moviepy import ImageClip, AudioClip, concatenate_videoclips

OUT = Path("output")
OUT.mkdir(exist_ok=True)

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def make_story():
    prompt = """
    Write an original emotional Hindi moral story.
    Duration: 40 seconds.
    5 short scenes with narration.
    Give a title and a clear moral.
    Return only the story in Hindi.
    """
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt
    )
    return response.text

def make_background(index):
    img = Image.new("RGB", (720, 1280), (20, 25, 55))
    draw = ImageDraw.Draw(img)

    random.seed(index)
    for _ in range(90):
        x = random.randint(0, 720)
        y = random.randint(0, 1280)
        draw.ellipse((x, y, x+3, y+3), fill="white")

    draw.text((55, 600), "AI MORAL STORY", fill="white")
    draw.text((55, 660), f"SCENE {index+1}", fill="yellow")
    return img

def make_video(story):
    scenes = []
    for i in range(5):
        image = make_background(i)
        path = OUT / f"scene_{i}.png"
        image.save(path)
        clip = ImageClip(str(path)).with_duration(8)
        scenes.append(clip)

    video = concatenate_videoclips(scenes, method="compose")
    video.write_videofile(
        str(OUT / "moral_story.mp4"),
        fps=24,
        codec="libx264",
        audio=False
    )

    (OUT / "story.txt").write_text(story, encoding="utf-8")
    print("DEMO VIDEO CREATED SUCCESSFULLY")

if __name__ == "__main__":
    story = make_story()
    print(story)
    make_video(story)
  
