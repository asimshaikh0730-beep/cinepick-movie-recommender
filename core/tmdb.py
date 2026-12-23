"""Optional TMDB API client for fetching movie posters and fresh metadata."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

import requests
from dotenv import load_dotenv

load_dotenv()

TMDB_API_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"
TMDB_BACKDROP_BASE = "https://image.tmdb.org/t/p/w1280"
REQUEST_TIMEOUT = 4.0


@dataclass(frozen=True)
class TMDBDetails:
    """Enriched details returned by TMDB API, when configured and reachable."""

    poster_url: Optional[str] = None
    backdrop_url: Optional[str] = None
    rating: Optional[float] = None
    release_year: Optional[str] = None
    overview: Optional[str] = None
    error: Optional[str] = None


def get_api_key() -> str:
    """Read TMDB_API_KEY from environment (.env) with a safe fallback to st.secrets."""
    load_dotenv(override=False)
    env_key = (os.getenv("TMDB_API_KEY") or "").strip()
    if env_key:
        return env_key
    try:
        import streamlit as st

        secret_val = st.secrets.get("TMDB_API_KEY", "")
        return str(secret_val or "").strip()
    except Exception:
        return ""


def is_configured() -> bool:
    """Return True if a non-empty, non-placeholder TMDB API key is set."""
    key = get_api_key()
    return bool(key) and key.lower() not in {"your_tmdb_api_key_here", "your_api_key"}


def fetch_movie_details(movie_id: int, api_key: str) -> TMDBDetails:
    """Fetch poster and summary metadata from TMDB for a single movie ID."""
    if not api_key:
        return TMDBDetails()

    try:
        resp = requests.get(
            f"{TMDB_API_BASE}/movie/{int(movie_id)}",
            params={"api_key": api_key, "language": "en-US"},
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 401:
            return TMDBDetails(error="Invalid TMDB API key (401 Unauthorized).")
        if resp.status_code == 404:
            return TMDBDetails(error="Movie not found on TMDB.")
        if resp.status_code >= 400:
            return TMDBDetails(error=f"TMDB API error ({resp.status_code}).")

        data = resp.json()
        poster_path = data.get("poster_path")
        backdrop_path = data.get("backdrop_path")
        release_date = str(data.get("release_date") or "")
        vote_avg = data.get("vote_average")

        return TMDBDetails(
            poster_url=f"{TMDB_IMAGE_BASE}{poster_path}" if poster_path else None,
            backdrop_url=f"{TMDB_BACKDROP_BASE}{backdrop_path}" if backdrop_path else None,
            rating=round(float(vote_avg), 1) if isinstance(vote_avg, (int, float)) and vote_avg > 0 else None,
            release_year=release_date[:4] if len(release_date) >= 4 and release_date[:4].isdigit() else None,
            overview=(str(data.get("overview") or "").strip() or None),
        )
    except requests.Timeout:
        return TMDBDetails(error="TMDB request timed out.")
    except requests.RequestException:
        return TMDBDetails(error="Could not reach TMDB API.")
    except (ValueError, KeyError, TypeError):
        return TMDBDetails(error="Unexpected TMDB response.")
