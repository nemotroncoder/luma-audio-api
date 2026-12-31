from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import yt_dlp

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Baad mein apna Luma domain daal dena
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/stream")
def get_stream(q: str = Query(..., min_length=2)):
    ydl_opts = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "default_search": "ytsearch1",
    }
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