import os
import random
import time
from pathlib import Path

from google import genai
from PIL import Image, ImageDraw, ImageFont
from moviepy import ImageClip, concatenate_videoclips

OUT = Path("output")
OUT.mkdir(exist_ok=True)
API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY repository secret is missing.")
client = genai.Client(api_key=API_KEY)
MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]


def make_story():
    prompt = """
Write an original emotional Hindi moral story for a YouTube Short.
Length: about 90-120 Hindi words. Include a short title first and a clear moral.
Return only the story in Hindi.
"""
    last_error = None
    for model in MODELS:
        for attempt in range(3):
            try:
                print(f"Generating story with {model}, attempt {attempt + 1}/3")
                response = client.models.generate_content(model=model, contents=prompt)
                story = (response.text or "").strip()
                if story:
                    return story
                raise RuntimeError("Gemini returned empty text")
            except Exception as exc:
                last_error = exc
                message = str(exc)
                retryable = any(code in message for code in (
                    "429", "500", "502", "503", "504",
                    "UNAVAILABLE", "RESOURCE_EXHAUSTED", "INTERNAL"
                ))
                print(f"Gemini error: {message}")
                if not retryable or attempt == 2:
                    break
                delay = min(30, 5 * (2 ** attempt)) + random.randint(0, 3)
                print(f"Retrying after {delay}s")
                time.sleep(delay)
    raise RuntimeError(f"All Gemini models failed: {last_error}")


def make_background(index, caption):
    image = Image.new("RGB", (720, 1280), (17, 24, 48))
    draw = ImageDraw.Draw(image)
    random.seed(index + 10)
    for _ in range(100):
        x, y = random.randint(0, 720), random.randint(0, 1280)
        draw.ellipse((x, y, x + 3, y + 3), fill=(220, 225, 255))
    draw.rounded_rectangle((35, 430, 685, 850), radius=28,
                           fill=(35, 45, 78), outline=(230, 190, 90), width=3)
    draw.text((65, 485), "HINDI MORAL STORY", fill=(255, 220, 120))
    draw.text((65, 550), f"SCENE {index + 1}", fill="white")

    font_path = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"
    try:
        hindi_font = ImageFont.truetype(font_path, 34)
    except OSError:
        hindi_font = ImageFont.load_default()

    # Wrap Hindi text into short readable lines.
    words = caption.split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if len(candidate) > 28 and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    draw.multiline_text((65, 650), "\\n".join(lines[:5]),
                        font=hindi_font, fill=(255, 255, 255), spacing=18)
    return image


def make_video(story):
    lines = [line.strip() for line in story.splitlines() if line.strip()]
    title = lines[0] if lines else "A Moral Story"
    body = " ".join(lines[1:]) if len(lines) > 1 else story
    words = body.split()
    chunks = [" ".join(words[i:i + 12]) for i in range(0, len(words), 12)] or ["A new story"]

    clips = []
    for i in range(5):
        image = make_background(i, chunks[min(i, len(chunks) - 1)])
        image_path = OUT / f"scene_{i}.png"
        image.save(image_path)
        clips.append(ImageClip(str(image_path)).with_duration(8))

    video = concatenate_videoclips(clips, method="compose")
    video_path = OUT / "moral_story.mp4"
    video.write_videofile(str(video_path), fps=24, codec="libx264",
                          audio=False, logger="bar")
    (OUT / "story.txt").write_text(title + "\n\n" + story, encoding="utf-8")
    if not video_path.exists() or video_path.stat().st_size == 0:
        raise RuntimeError("Video file was not created.")
    print(f"VIDEO CREATED: {video_path} ({video_path.stat().st_size} bytes)")


if __name__ == "__main__":
    story = make_story()
    print("\n--- GENERATED HINDI STORY ---\n" + story)
    make_video(story)
