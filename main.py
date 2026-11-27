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
MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]


def make_story():
    prompt = """
Write an original emotional Hindi moral story for a YouTube Short.
Length: about 90-120 Hindi words.
Structure: a strong opening, a simple human situation, an emotional turning point,
and a clear moral at the end.
Return only the story in Hindi, with a short Hindi title on the first line.
"""
    last_error = None
    for model in MODELS:
        for attempt in range(3):
            try:
                print(f"Generating story with {model} (attempt {attempt + 1}/3)")
                response = client.models.generate_content(model=model, contents=prompt)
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
                print(f"{model} error: {message}")
                if not retryable or attempt == 2:
                    break
                delay = min(30, 5 * (2 ** attempt)) + random.randint(0, 3)
                print(f"Temporary error; retrying in {delay} seconds.")
                time.sleep(delay)
    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")

