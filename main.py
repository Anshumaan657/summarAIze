from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from urllib.parse import urlparse, parse_qs

from core.transcript import (
    get_transcript,
    extract_bullet_points,
    generate_flowchart_code,
)
from services.llm_service import summarize_with_gemini

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class VideoRequest(BaseModel):
    url: str


def extract_video_id(url: str) -> str:
    parsed_url = urlparse(url)

    if parsed_url.hostname == "youtu.be":
        return parsed_url.path[1:]

    if parsed_url.hostname in ("www.youtube.com", "youtube.com", "m.youtube.com"):
        if parsed_url.path == "/watch":
            return parse_qs(parsed_url.query).get("v", [""])[0]

        if parsed_url.path.startswith("/embed/") or parsed_url.path.startswith("/v/"):
            return parsed_url.path.split("/")[2]

        if parsed_url.path.startswith("/shorts/"):
            return parsed_url.path.split("/")[2]

    return ""


@app.get("/")
def home():
    return {"message": "Welcome to SummarAIze API"}


@app.post("/fetch_transcript")
def fetch_transcript(data: VideoRequest):
    video_id = extract_video_id(data.url)

    if not video_id:
        return {"error": "Invalid YouTube URL"}

    transcript = get_transcript(video_id, "en")

    if not transcript:
        return {"error": "Transcript not available."}

    return {"transcript": transcript}


@app.post("/summarize")
def summarize(data: VideoRequest):
    video_id = extract_video_id(data.url)

    if not video_id:
        return {"error": "Invalid YouTube URL"}

    transcript = get_transcript(video_id, "en")

    if not transcript:
        return {"error": "Transcript not available."}

    gemini_summary = summarize_with_gemini(transcript)

    if gemini_summary:
        return {
            "summary_source": "gemini",
            "extractive_summary": gemini_summary["extractive_summary"],
            "abstractive_summary": gemini_summary["abstractive_summary"],
        }

    fallback_summary = extract_bullet_points(transcript, num_points=5)

    return {
        "summary_source": "tfidf_fallback",
        "extractive_summary": fallback_summary,
        "abstractive_summary": (
            "Abstractive summary is unavailable because Gemini could not be reached "
            "or the Gemini API key is not configured."
        ),
    }


@app.post("/generate_flowchart")
def generate_flowchart(data: VideoRequest):
    video_id = extract_video_id(data.url)

    if not video_id:
        return {"error": "Invalid YouTube URL"}

    transcript = get_transcript(video_id, "en")

    if not transcript:
        return {"error": "Transcript not available."}

    flowchart = generate_flowchart_code(transcript)

    return {"flowchart": flowchart}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
