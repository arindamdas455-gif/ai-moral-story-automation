import os
import random
import time
import zipfile
from pathlib import Path
from datetime import datetime, timezone

from google import genai

OUT = Path("output")
OUT.mkdir(exist_ok=True)
API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY repository secret is missing.")

client = genai.Client(api_key=API_KEY)
MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]


def ask_gemini(prompt, label):
    last_error = None
    for model in MODELS:
        for attempt in range(3):
            try:
                print(f"{label}: {model}, attempt {attempt + 1}/3")
                response = client.models.generate_content(model=model, contents=prompt)
                result = (response.text or "").strip()
                if result:
                    return result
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
    raise RuntimeError(f"{label} failed on all available models: {last_error}")


def make_story():
    prompt = """
Write a powerful, original Hindi emotional moral story for a 3-minute YouTube
landscape film. Aim for 380-450 Hindi words so narration can fill about 3 minutes.
Audience: family-friendly Indian viewers. Use a strong opening hook in the first
10 seconds, clear stakes, emotional build-up, a surprising but believable twist,
natural dialogue, and a satisfying ending with a memorable moral.
Use 3-4 characters maximum. Keep locations practical for AI video generation.
Make the story cinematic and visually describable. Avoid clichés where possible.
Output in Hindi only, with this structure:
शीर्षक: ...
कहानी:
...
संवाद:
...
सीख: ...
Do not include production notes or scene prompts.
"""
    return ask_gemini(prompt, "Generating 3-minute Hindi story")


def make_scene_prompts(story):
    prompt = f"""
You are a professional live-action AI film director and Google Flow prompt engineer.
Turn the Hindi story below into 10 consecutive cinematic scenes covering the entire
story, designed to be assembled into one approximately 3-minute film.

STORY:
{story}

Return in Hindi/English mix suitable for Google Flow. Include:
1. A concise character bible first: exact age, face, hair, clothing, body type.
2. Exactly 10 numbered scene prompts in chronological order.
3. For every scene specify: duration target (total across scenes about 180 seconds),
visual action, natural body movement, facial expressions, camera movement, location,
lighting, ambient sound, exact Hindi dialogue/voice-over where applicable.
4. Keep every character's face, hairstyle, age and clothing consistent across scenes.
5. Include realistic walking, running, sitting, hand gestures and accurate speaking
mouth movements whenever dialogue occurs.
6. Use live-action photorealism, Indian setting, cinematic natural lighting, 16:9.
7. Avoid text rendered inside footage, watermarks, cartoon look, frozen characters,
unrealistic physics, face changes, extra fingers and random costume changes.
8. End with a strong emotional final shot and moral.
Make each scene prompt self-contained but repeat the character consistency details.
Do not change the story or invent a different ending.
"""
    return ask_gemini(prompt, "Generating Flow scene prompts")


def build_master_prompt(story, scenes):
    return f"""GOOGLE FLOW AGENT — CREATE A COMPLETE CINEMATIC FILM

Create a complete approximately 3-minute (180-second) ultra-realistic live-action
Hindi short film from the story and scene plan below. This is the full film, NOT a
trailer, teaser, storyboard, slideshow, or single still image.

OUTPUT:
- Landscape 16:9 throughout (target 1920x1080 or highest available).
- Approximately 180 seconds total runtime.
- Realistic live-action Indian characters and locations.
- Natural Hindi dialogue, believable voice acting and accurate lip-sync.
- Natural human motion: walking, running, sitting, turning, hand gestures,
  emotional reactions and realistic interaction with objects.
- Cinematic camera movement, close-ups, medium shots and establishing shots.
- Natural ambient sound and subtle emotional background music.
- Maintain exact character identity, age, face, hairstyle and clothing continuity.
- Generate all scenes in chronological order and assemble them into one continuous film.
- Use transitions that preserve story continuity. Do not end after the first clip.
- Do not generate subtitles or random text inside footage; captions can be added later.
- If one generation cannot cover the full runtime, create the scenes as separate clips
  and use the available Flow scene/timeline tools to assemble them in order.
- Do not claim completion unless the full sequence has actually been generated.

FULL HINDI STORY:
{story}

CHARACTER BIBLE AND SCENE-BY-SCENE DIRECTOR PLAN:
{scenes}

FINAL QUALITY CHECK:
Check that the same characters appear consistently, every scene follows the story,
dialogue is audible and synchronized, the film is landscape 16:9, and the ending is
complete. Produce the assembled film if the available Flow tools support it.
"""


def write_pack(story, scenes):
    master = build_master_prompt(story, scenes)
    character_start = scenes.find("CHARACTER")
    scene_start = scenes.find("1.")
    if character_start >= 0 and scene_start > character_start:
        character_bible = scenes[character_start:scene_start].strip()
    else:
        character_bible = "Use the character bible at the beginning of SCENE_PROMPTS.txt."

    (OUT / "STORY_HINDI.txt").write_text(story + "\n", encoding="utf-8")
    (OUT / "MASTER_PROMPT_GOOGLE_FLOW.txt").write_text(master + "\n", encoding="utf-8")
    (OUT / "SCENE_PROMPTS.txt").write_text(scenes + "\n", encoding="utf-8")
    (OUT / "CHARACTER_BIBLE.txt").write_text(character_bible + "\n", encoding="utf-8")
    readme = """GOOGLE FLOW STORY PACK

Start here:
1. Open MASTER_PROMPT_GOOGLE_FLOW.txt.
2. Copy the complete prompt and paste it into Google Flow Agent.
3. Ask Flow Agent to create all scenes in order and assemble the complete 16:9 film.
4. If Flow creates separate clips, arrange them in SceneBuilder/timeline in scene order.
5. Export the finished video in the highest available quality.

Other files:
- STORY_HINDI.txt: complete Hindi story
- SCENE_PROMPTS.txt: 10 detailed scene prompts and character continuity guide
- CHARACTER_BIBLE.txt: character reference notes

Important: This pack prepares prompts automatically. Google Flow generation, clip assembly
and export may still require user interaction. A 3-minute single-click generation is not
guaranteed by Flow.
"""
    (OUT / "READ_ME_FIRST.txt").write_text(readme, encoding="utf-8")

    zip_path = OUT / "GOOGLE_FLOW_3_MIN_STORY_PACK.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in (
            "READ_ME_FIRST.txt",
            "MASTER_PROMPT_GOOGLE_FLOW.txt",
            "STORY_HINDI.txt",
            "SCENE_PROMPTS.txt",
            "CHARACTER_BIBLE.txt",
        ):
            archive.write(OUT / name, arcname=name)
    print(f"STORY PACK CREATED: {zip_path} ({zip_path.stat().st_size} bytes)")


if __name__ == "__main__":
    story = make_story()
    scenes = make_scene_prompts(story)
    write_pack(story, scenes)
    print("\nSUCCESS: Google Flow story pack is ready.")
