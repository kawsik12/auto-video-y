import os, random, datetime, json, urllib.request, urllib.parse
from pathlib import Path

# ========== 1. আজকে Short নাকি Long? ==========
today = datetime.date.today()
day_num = today.timetuple().tm_yday
is_short = (day_num % 2 == 1)  # বিজোড় দিন = Short, জোড় দিন = Long
print(f"Today: {today} | is_short: {is_short}")

# ========== 2. Gemini দিয়ে গল্প ==========
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
topics = ["ভূতের গল্প", "ইমোশনাল মায়ের গল্প", "চালাক ছেলের গল্প", "গ্রামের ভয়ের গল্প"]
topic = random.choice(topics)

if is_short:
    prompt = f"বাংলায় 40 সেকেন্ডের একটা ভাইরাল {topic} লিখো। প্রথম লাইনে এমন হুক দাও যাতে মানুষ থেমে যায়। শুধু গল্পটা দাও, 90 শব্দের মধ্যে। কোনো শিরোনাম দিও না।"
    title_suffix = "Shorts"
else:
    prompt = f"বাংলায় 5 মিনিটের একটা ভাইরাল {topic} লিখো। শুরুতে হুক, মাঝে টুইস্ট, শেষে শিক্ষা থাকবে। শুধু গল্পটা দাও, 600 শব্দের মধ্যে।"
    title_suffix = "গল্প"

story = ""
try:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_KEY}"
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as res:
        story = json.loads(res.read())["candidates"][0]["content"]["parts"][0]["text"]
    print("Gemini Story OK ✅")
except Exception as e:
    print("Gemini failed:", e)
    story = "এক গ্রামে এক ছেলে ছিল, সে কখনো হার মানতো না। এক রাতে তার জীবন বদলে গেল। সে সাহস করে এগিয়ে গেল আর গ্রামের সবাই তাকে নিয়ে গর্ব করলো।"

Path("story.txt").write_text(story, encoding="utf-8")
print("STORY:", story[:300])

# ========== 3. ভয়েস বানানো ==========
voice_ok = False
try:
    from gtts import gTTS
    tts = gTTS(text=story[:2500], lang='bn', slow=False)
    tts.save("voice.mp3")
    voice_ok = True
    print("Voice OK ✅")
except Exception as e:
    print("Voice failed:", e)

# ========== 4. ভিডিও বানানো (জুম ইফেক্ট) ==========
video_file = "final_video.mp4"
try:
    from PIL import Image, ImageDraw, ImageFont
    from moviepy.editor import ImageClip, AudioFileClip

    W, H = (1080, 1920) if is_short else (1280, 720)
    img = Image.new('RGB', (W, H), (8, 8, 28))
    d = ImageDraw.Draw(img)
    # উপরে টাইটেল
    d.rectangle([0, 0, W, 220], fill=(180, 30, 30))
    d.text((40, 60), "ARINDHI DE - GOLPO", fill=(255,255,255))
    # মাঝে গল্পের প্রথম লাইন
    d.text((40, H//2 - 100), story[:80], fill=(255,255,255))
    d.text((40, H//2), story[80:160], fill=(220,220,220))
    # নিচে
    d.rectangle([0, H-180, W, H], fill=(0,0,0))
    d.text((40, H-120), "Subscribe Korun ❤️", fill=(255,255,0))
    img.save("bg.jpg")

    if voice_ok:
        audio = AudioFileClip("voice.mp3")
        duration = audio.duration
    else:
        audio = None
        duration = 45 if is_short else 300

    # জুম ইফেক্ট - আস্তে আস্তে বড় হবে, মনে হবে ক্যামেরা নড়তেছে
    clip = ImageClip("bg.jpg").set_duration(duration)
    clip = clip.resize(lambda t: 1 + 0.10 * t / duration)
    clip = clip.set_position('center')
    if audio:
        clip = clip.set_audio(audio)
    clip.write_videofile(video_file, fps=24, codec='libx264', audio_codec='aac', logger=None)
    print("Video OK ✅")
except Exception as e:
    print("Video failed:", e)
    raise

# ========== 5. ইউটিউবে আপলোড ==========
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

    title = f"{topic} | {title_suffix} | Arindhi De Golpo"
    if is_short:
        title = f"{topic} - 40 Sec Golpo #shorts"
    desc = f"{story[:800]}\n\n#banglagolpo #golpo #arindhide #shorts #viral #bangla"

    body = {
        "snippet": {"title": title, "description": desc, "tags": ["bangla golpo", "golpo", "viral", "shorts"], "categoryId": "24"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    media = MediaFileUpload(video_file, mimetype="video/mp4", resumable=True, chunksize=1024*1024*8)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = req.execute()
    print("UPLOAD SUCCESS ✅ Video ID:", resp.get("id"))
except Exception as e:
    print("UPLOAD FAILED ❌", e)
    raise
