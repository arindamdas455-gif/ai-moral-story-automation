import os
import random
import time
from pathlib import Path

from google import genai
from PIL import Image, ImageDraw
from moviepy import ImageClip, concatenate_videoclips

OUT = Path("output")
OUT.mkdir(exist_ok=True)

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY repository secret is missing.")

client = genai.Client(api_key=API_KEY)
MODEL = "gemini-2.5-flash"


def make_story():
    prompt = """
Write an original emotional Hindi moral story for a YouTube Short.
Length: about 90-120 Hindi words.
Structure: a strong opening, a simple human situation, an emotional turning point,
and a clear moral at the end.
Return only the story in Hindi, with a short Hindi title on the first line.
"""
    last_error = None
    for attempt in range(5):
        try:
            print(f"Generating story with {MODEL} (attempt {attempt + 1}/5)")
            response = client.models.generate_content(model=MODEL, contents=prompt)
            story = (response.text or "").strip()
            if not story:
                raise RuntimeError("Gemini returned an empty story.")
            return story
        except Exception as exc:
            last_error = exc
            message = str(exc)
            retryable = any(code in message for code in (
                "429", "500", "502", "503", "504",
                "UNAVAILABLE", "RESOURCE_EXHAUSTED", "INTERNAL"
            ))
            print(f"Gemini error: {message}")
            if not retryable or attempt == 4:
                break
            delay = min(60, 5 * (2 ** attempt)) + random.randint(0, 3)
            print(f"Temporary error; retrying in {delay} seconds.")
            time.sleep(delay)
    raise RuntimeError(f"Gemini story generation failed: {last_error}")


def make_background(index, caption):
    image = Image.new("RGB", (720, 1280), (17, 24, 48))
    draw = ImageDraw.Draw(image)
    random.seed(index + 10)
    for _ in range(100):
        x = random.randint(0, 720)
        y = random.randint(0, 1280)
        draw.ellipse((x, y, x + 3, y + 3), fill=(220, 225, 255))
    draw.rounded_rectangle((35, 430, 685, 850), radius=28,
                           fill=(35, 45, 78), outline=(230, 190, 90), width=3)
    draw.text((65, 485), "HINDI MORAL STORY", fill=(255, 220, 120))
    draw.text((65, 550), f"SCENE {index + 1}", fill="white")
    draw.text((65, 650), caption[:70], fill=(220, 230, 255))
    return image


def make_video(story):
    lines = [line.strip() for line in story.splitlines() if line.strip()]
    title = lines[0] if lines else "A Moral Story"
    body = " ".join(lines[1:]) if len(lines) > 1 else story
    words = body.split()
    chunks = [" ".join(words[i:i + 12]) for i in range(0, len(words), 12)]
    if not chunks:
        chunks = ["A new story"]

    scenes = []
    for i in range(5):
        image = make_background(i, chunks[min(i, len(chunks) - 1)])
        path = OUT / f"scene_{i}.png"
        image.save(path)
        scenes.append(ImageClip(str(path)).with_duration(8))

    video = concatenate_videoclips(scenes, method="compose")
    video.write_videofile(str(OUT / "moral_story.mp4"), fps=24,
                          codec="libx264", audio=False, logger="bar")
    (OUT / "story.txt").write_text(title + "\n\n" + story, encoding="utf-8")
    print("DEMO VIDEO CREATED:", OUT / "moral_story.mp4")


if __name__ == "__main__":
    story = make_story()
    print("\n--- GENERATED HINDI STORY ---\n")
    print(story)
    make_video(story)
