import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")


def summarize_with_gemini(transcript: str):
    if not GEMINI_API_KEY:
        return None

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash-lite:generateContent?key={GEMINI_API_KEY}"
    )

    prompt = f"""
You are SummarAIze, a careful YouTube transcript summarizer.

Return ONLY valid JSON with this exact shape:
{{
  "extractive_summary": [
    "5 to 7 concise bullet points that stay close to the transcript wording"
  ],
  "abstractive_summary": "One natural paragraph of 5 to 7 sentences that explains the main idea, key points, and conclusion."
}}

Rules:
- Do not invent facts.
- Use only information present in the transcript.
- Keep extractive_summary close to the transcript wording.
- Make abstractive_summary smooth, clear, and readable.
- Do not wrap the JSON in markdown.

Transcript:
{transcript}
"""

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
    }

    try:
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()

        data = response.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = json.loads(text)

        extractive_summary = parsed.get("extractive_summary")
        abstractive_summary = parsed.get("abstractive_summary")

        if not isinstance(extractive_summary, list) or not isinstance(abstractive_summary, str):
            return None

        return {
            "extractive_summary": [str(point).strip() for point in extractive_summary if str(point).strip()],
            "abstractive_summary": abstractive_summary.strip(),
        }

    except Exception as error:
        print(f"Gemini summarization failed: {error}")
        return None


def summarize_with_deepseek(transcript: str):
    if not DEEPSEEK_API_KEY:
        return "DeepSeek API key not configured."

    url = "https://api.deepseek.com/chat/completions"

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an expert video summarizer. "
                    "Provide concise, accurate summaries."
                ),
            },
            {
                "role": "user",
                "content": f"""
Summarize the following YouTube transcript.

Provide:
1. A concise paragraph summary (5–7 lines)
2. 6–10 key bullet points
3. Main takeaway

Transcript:
{transcript}
""",
            },
        ],
        "temperature": 0.3,
    }

    try:
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=60,
        )

        response.raise_for_status()

        data = response.json()

        return data["choices"][0]["message"]["content"]

    except Exception as e:
        return f"DeepSeek summarization failed: {str(e)}"
