import os, random, datetime, json, urllib.request
from pathlib import Path

# 1. আজকে Short নাকি Long?
today = datetime.date.today()
day_num = today.timetuple().tm_yday
is_short = (day_num % 2 == 1)
print(f"Today: {today} | is_short: {is_short}")

# 2. Gemini দিয়ে গল্প
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
topics = ["Bhuter Golpo", "Emotional Mayer Golpo", "Chalak Cheler Golpo", "Gramer Voyar Golpo"]
topic_bn = ["ভূতের গল্প", "ইমোশনাল মায়ের গল্প", "চালাক ছেলের গল্প", "গ্রামের ভয়ের গল্প"]
idx = random.randrange(len(topics))
topic = topics[idx]
topic_display = topic_bn[idx]

if is_short:
    prompt = f"Banglay 40 second er ekta viral {topic_display} likho. Prothom line e emon hook dao jate manush theme jay. Shudhu golpo ta dao, 90 shobder moddhe."
else:
    prompt = f"Banglay 5 minute er ekta viral {topic_display} likho. Shurute hook, majhe twist, sheshe shikkha thakbe. Shudhu golpo ta dao, 600 shobder moddhe."

story = ""
try:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_KEY}"
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as res:
        story = json.loads(res.read())["candidates"][0]["content"]["parts"][0]["text"]
    print("Gemini OK")
except Exception as e:
    print("Gemini failed:", e)
    story = "Ek grame ek chele chilo, se kokhono har manto na. Ek rate tar jibon bodle gelo. Se sahos kore egiye gelo ar gramer sobai take niye gorbo korlo."

Path("story.txt").write_text(story, encoding="utf-8")
print("STORY:", story[:300])

# 3. Voice - Bangla
voice_ok = False
try:
    from gtts import gTTS
    tts = gTTS(text=story[:2500], lang='bn', slow=False)
    tts.save("voice.mp3")
    voice_ok = True
    print("Voice OK")
except Exception as e:
    print("Voice failed:", e)

# 4. Video - English text only, no zoom, 100% stable
video_file = "final_video.mp4"
try:
    from PIL import Image, ImageDraw
    from moviepy.editor import ImageClip, AudioFileClip

    W, H = (1080, 1920) if is_short else (1280, 720)
    img = Image.new('RGB', (W, H), (8, 8, 28))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 220], fill=(180, 30, 30))
    d.text((40, 60), "ARINDHI DE - GOLPO", fill=(255, 255, 255))
    d.text((40, H//2 - 80), topic.upper(), fill=(255, 255, 0))
    d.text((40, H//2), "Bangla Golpo - Listen Till End", fill=(255, 255, 255))
    d.rectangle([0, H-180, W, H], fill=(0, 0, 0))
    d.text((40, H-120), "Subscribe Korun", fill=(255, 255, 0))
    img.save("bg.jpg")

    if voice_ok:
        audio = AudioFileClip("voice.mp3")
        duration = audio.duration
    else:
        audio = None
        duration = 45 if is_short else 300

    clip = ImageClip("bg.jpg").set_duration(duration)
    clip = clip.set_position('center')
    if audio:
        clip = clip.set_audio(audio)
    clip.write_videofile(video_file, fps=24, codec='libx264', audio_codec='aac', logger=None)
    print("Video OK")
except Exception as e:
    print("Video failed:", e)
    raise

# 5. YouTube Upload
try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=os.environ.get("YT_REFRESH_TOKEN"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ.get("YT_CLIENT_ID"),
        client_secret=os.environ.get("YT_CLIENT_SECRET"),
        scopes=["https://www.googleapis.com/auth/youtube.upload"]
    )
    youtube = build("youtube", "v3", credentials=creds)

    if is_short:
        title = f"{topic_display} - 40 Sec Golpo #shorts"
    else:
        title = f"{topic_display} | Golpo | Arindhi De Golpo"

    desc = f"{story[:800]}\n\n#banglagolpo #golpo #arindhide #shorts #viral #bangla"
    body = {
        "snippet": {"title": title, "description": desc, "tags": ["bangla golpo", "golpo", "viral", "shorts"], "categoryId": "24"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    media = MediaFileUpload(video_file, mimetype="video/mp4", resumable=True, chunksize=1024*1024*8)
    resp = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    print("UPLOAD SUCCESS Video ID:", resp.get("id"))
except Exception as e:
    print("UPLOAD FAILED", e)
    raise
