import base64
import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import yt_dlp

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

COOKIE_FILE = "/tmp/cookies.txt"


def ensure_cookies():
    b64 = os.getenv("YOUTUBE_COOKIES_B64")
    if b64 and not os.path.exists(COOKIE_FILE):
        with open(COOKIE_FILE, "wb") as f:
            f.write(base64.b64decode(b64))
    return COOKIE_FILE if os.path.exists(COOKIE_FILE) else None


@app.get("/health")
def health():
    return {"ok": True, "cookies_loaded": bool(ensure_cookies())}


@app.get("/stream")
def get_stream(q: str = Query(..., min_length=2)):
    cookie_path = ensure_cookies()
    ydl_opts = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "default_search": "ytsearch1",
        "extractor_args": {
            "youtube": {
                "player_client": ["tv_embedded", "ios", "mweb", "web"]
            }
        },
    }
    if cookie_path:
        ydl_opts["cookiefile"] = cookie_path

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(q, download=False)
            if "entries" in info and info["entries"]:
                info = info["entries"][0]
            if not info:
                raise HTTPException(status_code=404, detail="No stream found")

            stream_url = info.get("url")
            if not stream_url and info.get("formats"):
                audio_formats = [
                    f for f in info["formats"]
                    if f.get("url") and f.get("acodec") not in (None, "none")
                ]
                if audio_formats:
                    audio_formats.sort(key=lambda f: f.get("abr") or 0, reverse=True)
                    stream_url = audio_formats[0]["url"]

            if not stream_url:
                raise HTTPException(status_code=404, detail="No playable audio URL found")

            return {
                "title": info.get("title"),
                "channel": info.get("uploader"),
                "duration": info.get("duration"),
                "videoId": info.get("id"),
                "url": stream_url,
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))