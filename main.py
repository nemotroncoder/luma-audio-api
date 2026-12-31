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
    return {
        "ok": True,
        "cookies_loaded": bool(ensure_cookies()),
        "yt_dlp_version": yt_dlp.version.__version__,
    }


@app.get("/stream")
def get_stream(q: str = Query(..., min_length=2)):
    cookie_path = ensure_cookies()
    ydl_opts = {
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "default_search": "ytsearch1",
        "ignore_no_formats_error": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "ios", "mweb"]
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
                raise HTTPException(status_code=404, detail="No video found")

            formats = info.get("formats") or []
            audio_formats = [
                f for f in formats
                if f.get("url") and f.get("acodec") not in (None, "none")
            ]

            if not audio_formats:
                return {
                    "ok": False,
                    "videoId": info.get("id"),
                    "title": info.get("title"),
                    "reason": "No direct audio URL returned by YouTube",
                    "format_count": len(formats),
                    "yt_dlp_version": yt_dlp.version.__version__,
                }

            audio_formats.sort(key=lambda f: f.get("abr") or 0, reverse=True)
            best = audio_formats[0]

            return {
                "ok": True,
                "title": info.get("title"),
                "channel": info.get("uploader"),
                "duration": info.get("duration"),
                "videoId": info.get("id"),
                "ext": best.get("ext"),
                "abr": best.get("abr"),
                "url": best["url"],
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))