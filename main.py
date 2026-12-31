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
    ydl_opts = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "default_search": "ytsearch1",
        "extractor_args": {"youtube": {"player_client": ["android", "web"]}},
    }
    cookie_path = ensure_cookies()
    if cookie_path:
        ydl_opts["cookiefile"] = cookie_path

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(q, download=False)
            if "entries" in info and info["entries"]:
                info = info["entries"][0]
            if not info or not info.get("url"):
                raise HTTPException(status_code=404, detail="No stream found")
            return {
                "title": info.get("title"),
                "channel": info.get("uploader"),
                "duration": info.get("duration"),
                "videoId": info.get("id"),
                "url": info.get("url"),
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))