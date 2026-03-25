import re
import json
import os
import logging
from urllib.parse import urlparse, parse_qs

import requests

logger = logging.getLogger(__name__)


# ─── YouTube helpers ──────────────────────────────────────────────────────────

def extract_video_id(url_or_id: str) -> str | None:
    """Extract YouTube video ID from various URL formats or bare ID."""
    url_or_id = url_or_id.strip()
    # bare ID
    if re.match(r'^[A-Za-z0-9_-]{11}$', url_or_id):
        return url_or_id
    parsed = urlparse(url_or_id)
    if parsed.hostname in ("www.youtube.com", "youtube.com", "m.youtube.com"):
        qs = parse_qs(parsed.query)
        return qs.get("v", [None])[0]
    if parsed.hostname == "youtu.be":
        return parsed.path.lstrip("/")
    return None


def get_video_info(video_id: str, api_key: str) -> dict | None:
    """Fetch video metadata from YouTube Data API v3."""
    if not api_key:
        return _mock_video_info(video_id)
    url = "https://www.googleapis.com/youtube/v3/videos"
    params = {
        "part": "snippet,contentDetails,statistics",
        "id": video_id,
        "key": api_key,
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("items", [])
        if not items:
            return None
        item = items[0]
        snippet = item["snippet"]
        stats = item.get("statistics", {})
        details = item.get("contentDetails", {})
        return {
            "video_id": video_id,
            "title": snippet.get("title", ""),
            "channel": snippet.get("channelTitle", ""),
            "thumbnail_url": (
                snippet.get("thumbnails", {})
                .get("maxres", snippet.get("thumbnails", {}).get("high", {}))
                .get("url", f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg")
            ),
            "duration": _parse_duration(details.get("duration", "")),
            "view_count": int(stats.get("viewCount", 0)),
            "published_at": snippet.get("publishedAt", "")[:10],
            "tags": ", ".join(snippet.get("tags", [])[:8]),
            "description": snippet.get("description", "")[:2000],
        }
    except Exception as e:
        logger.error("YouTube API error: %s", e)
        return None


def _parse_duration(iso_duration: str) -> str:
    """Convert ISO 8601 duration (PT1H2M3S) to HH:MM:SS."""
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso_duration)
    if not match:
        return "??:??"
    h, m, s = (int(x or 0) for x in match.groups())
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def _mock_video_info(video_id: str) -> dict:
    """Return mock data when no API key is configured (dev mode)."""
    return {
        "video_id": video_id,
        "title": f"Vidéo YouTube ({video_id})",
        "channel": "Chaîne inconnue",
        "thumbnail_url": f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg",
        "duration": "10:00",
        "view_count": 0,
        "published_at": "2024-01-01",
        "tags": "",
        "description": "Description non disponible (clé API YouTube manquante).",
    }


# ─── Transcript fetching ──────────────────────────────────────────────────────

def get_transcript(video_id: str) -> tuple[str, str]:
    """
    Try to fetch transcript via youtube-transcript-api.
    Returns (transcript_text, language_code).
    """
    try:
        from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, TranscriptsDisabled

        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        # Prefer French, then English, then any
        for lang in ["fr", "en"]:
            try:
                t = transcript_list.find_transcript([lang])
                entries = t.fetch()
                text = " ".join(e["text"] for e in entries)
                return text[:15000], lang
            except NoTranscriptFound:
                continue

        # Fallback: first available
        t = next(iter(transcript_list))
        entries = t.fetch()
        text = " ".join(e["text"] for e in entries)
        return text[:15000], t.language_code

    except Exception as e:
        logger.warning("Transcript unavailable for %s: %s", video_id, e)
        return "", "unknown"


# ─── AI Summarization ─────────────────────────────────────────────────────────

def summarize_with_claude(
    transcript: str,
    title: str,
    description: str,
    anthropic_api_key: str,
) -> dict:
    """
    Call Claude claude-haiku-4-5-20251001 to produce FR/EN summaries and key points.
    Falls back to description-based summary if no API key or transcript.
    """
    if not anthropic_api_key:
        return _fallback_summary(title, description)

    content_text = transcript if transcript else description
    if not content_text.strip():
        return _fallback_summary(title, description)

    prompt = f"""Tu es un assistant expert en résumé de contenu vidéo.

Titre de la vidéo : {title}
Contenu (transcript ou description) :
\"\"\"
{content_text[:12000]}
\"\"\"

Génère un JSON structuré UNIQUEMENT (sans markdown, sans commentaires) avec ces clés :
{{
  "summary_fr": "Résumé complet en français (3-5 paragraphes)",
  "summary_en": "Full English summary (3-5 paragraphs)",
  "key_points": ["point clé 1", "point clé 2", "point clé 3", "point clé 4", "point clé 5"]
}}"""

    try:
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-haiku-4-5-20251001",
                "max_tokens": 1500,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60,
        )
        resp.raise_for_status()
        raw = resp.json()["content"][0]["text"].strip()
        # Strip possible markdown fences
        raw = re.sub(r'^```json\s*', '', raw)
        raw = re.sub(r'\s*```$', '', raw)
        return json.loads(raw)
    except Exception as e:
        logger.error("Claude API error: %s", e)
        return _fallback_summary(title, description)


def _fallback_summary(title: str, description: str) -> dict:
    desc = description or "Aucune description disponible."
    return {
        "summary_fr": f"**{title}**\n\n{desc[:800]}",
        "summary_en": f"**{title}**\n\n{desc[:800]}",
        "key_points": [
            "Résumé basé sur la description (transcript non disponible)",
            "Configurez ANTHROPIC_API_KEY pour des résumés générés par IA",
            "Configurez YOUTUBE_API_KEY pour les métadonnées complètes",
        ],
    }
