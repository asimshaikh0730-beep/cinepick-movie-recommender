"""Read-only wrapper around the precomputed movie recommendation model."""

from __future__ import annotations

import ast
import difflib
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
MOVIES_PICKLE = BASE_DIR / "movies.pickle"
SIMILARITY_JOBLIB = BASE_DIR / "simlarity.joblib"  # Original notebook filename spelling
MOVIES_CSV = BASE_DIR / "tmdb_5000_movies.csv"


@dataclass(frozen=True)
class MovieMeta:
    """Display metadata for a single movie."""

    movie_id: int
    row_pos: int
    raw_title: str
    title: str
    label: str
    year: str
    genres: List[str]
    rating: Optional[float]
    vote_count: int
    overview: str
    runtime: Optional[int]
    tagline: str
    popularity: float
    similarity: Optional[float] = None


def _parse_genres(raw: object) -> List[str]:
    if not isinstance(raw, str) or not raw.strip():
        return []
    try:
        items = ast.literal_eval(raw)
        if isinstance(items, list):
            return [str(item.get("name", "")).strip() for item in items if item.get("name")]
    except (ValueError, SyntaxError):
        pass
    return []


def _format_year(raw_date: object) -> str:
    if not isinstance(raw_date, str) or len(raw_date.strip()) < 4:
        return "—"
    year = raw_date.strip()[:4]
    return year if year.isdigit() else "—"


def _safe_float(val: object) -> Optional[float]:
    try:
        num = float(val)
        return round(num, 1) if np.isfinite(num) and num > 0 else None
    except (TypeError, ValueError):
        return None


def _safe_int(val: object) -> Optional[int]:
    try:
        num = float(val)
        return int(num) if np.isfinite(num) and num > 0 else None
    except (TypeError, ValueError):
        return None


class MovieRecommender:
    """Loads precomputed model artifacts and serves top-N recommendations without altering model logic."""

    def __init__(self) -> None:
        if not MOVIES_PICKLE.exists():
            raise FileNotFoundError(f"Missing model file: {MOVIES_PICKLE.name}")
        if not SIMILARITY_JOBLIB.exists():
            raise FileNotFoundError(f"Missing similarity matrix: {SIMILARITY_JOBLIB.name}")

        with open(MOVIES_PICKLE, "rb") as fh:
            raw_df: pd.DataFrame = pickle.load(fh)

        self._similarity: np.ndarray = joblib.load(SIMILARITY_JOBLIB)
        self._df = raw_df.reset_index(drop=True)

        csv_lookup: Dict[int, Dict[str, object]] = {}
        if MOVIES_CSV.exists():
            csv_df = pd.read_csv(
                MOVIES_CSV,
                usecols=[
                    "id",
                    "title",
                    "genres",
                    "release_date",
                    "vote_average",
                    "vote_count",
                    "overview",
                    "runtime",
                    "tagline",
                    "popularity",
                ],
            )
            for row in csv_df.to_dict(orient="records"):
                try:
                    csv_lookup[int(row["id"])] = row
                except (TypeError, ValueError):
                    continue

        self.movies: List[MovieMeta] = []
        self._by_label: Dict[str, MovieMeta] = {}
        self._by_title_lower: Dict[str, List[MovieMeta]] = {}
        self._seen_labels: Dict[str, int] = {}

        for pos, row in enumerate(self._df.itertuples(index=False)):
            movie_id = int(row.id)
            raw_title = str(row.title)
            meta = csv_lookup.get(movie_id, {})

            display_title = str(meta.get("title") or raw_title.title()).strip()
            year = _format_year(meta.get("release_date"))
            genres = _parse_genres(meta.get("genres"))
            rating = _safe_float(meta.get("vote_average"))
            vote_count = _safe_int(meta.get("vote_count")) or 0
            overview = str(meta.get("overview") or "").strip()
            if overview.lower() == "nan":
                overview = ""
            runtime = _safe_int(meta.get("runtime"))
            tagline = str(meta.get("tagline") or "").strip()
            if tagline.lower() == "nan":
                tagline = ""
            popularity = _safe_float(meta.get("popularity")) or 0.0

            base_label = f"{display_title} ({year})" if year != "—" else display_title
            count = self._seen_labels.get(base_label, 0)
            self._seen_labels[base_label] = count + 1
            label = base_label if count == 0 else f"{base_label} [#{movie_id}]"

            item = MovieMeta(
                movie_id=movie_id,
                row_pos=pos,
                raw_title=raw_title,
                title=display_title,
                label=label,
                year=year,
                genres=genres,
                rating=rating,
                vote_count=vote_count,
                overview=overview,
                runtime=runtime,
                tagline=tagline,
                popularity=popularity,
            )
            self.movies.append(item)
            self._by_label[label.lower()] = item
            self._by_title_lower.setdefault(display_title.lower(), []).append(item)
            self._by_title_lower.setdefault(raw_title.lower(), []).append(item)

        self.labels: List[str] = [m.label for m in self.movies]
        self._label_titles_lower: List[str] = [m.title.lower() for m in self.movies]

    @property
    def total_movies(self) -> int:
        return len(self.movies)

    def resolve(self, query: str) -> Optional[MovieMeta]:
        """Resolve a dropdown label or typed movie title to a MovieMeta entry."""
        if not query or not query.strip():
            return None
        cleaned = query.strip().lower()
        if cleaned in self._by_label:
            return self._by_label[cleaned]
        matches = self._by_title_lower.get(cleaned)
        if matches:
            return max(matches, key=lambda m: m.popularity)
        return None

    def suggest_similar_titles(self, query: str, limit: int = 5) -> List[MovieMeta]:
        """Return close-matching catalog titles for an invalid/unknown search query."""
        if not query or not query.strip():
            return []
        cleaned = query.strip().lower()
        unique_titles = list(dict.fromkeys(self._label_titles_lower))
        close = difflib.get_close_matches(cleaned, unique_titles, n=limit, cutoff=0.45)
        results: List[MovieMeta] = []
        seen_ids = set()
        for match in close:
            for item in self._by_title_lower.get(match, []):
                if item.movie_id not in seen_ids:
                    seen_ids.add(item.movie_id)
                    results.append(item)
                    break
        return results[:limit]

    def recommend(self, query: str, top_n: int = 10) -> Tuple[Optional[MovieMeta], List[MovieMeta]]:
        """Run cosine-similarity lookup identical to movies.ipynb Cell 93 (positional index safe)."""
        target = self.resolve(query)
        if target is None:
            return None, []

        top_n = max(1, min(int(top_n), 50))
        scores = self._similarity[target.row_pos]
        ranked = sorted(enumerate(scores), reverse=True, key=lambda x: x[1])

        recommendations: List[MovieMeta] = []
        for idx, score in ranked[1:]:
            if len(recommendations) >= top_n:
                break
            candidate = self.movies[idx]
            if candidate.movie_id == target.movie_id:
                continue
            recommendations.append(
                MovieMeta(
                    movie_id=candidate.movie_id,
                    row_pos=candidate.row_pos,
                    raw_title=candidate.raw_title,
                    title=candidate.title,
                    label=candidate.label,
                    year=candidate.year,
                    genres=candidate.genres,
                    rating=candidate.rating,
                    vote_count=candidate.vote_count,
                    overview=candidate.overview,
                    runtime=candidate.runtime,
                    tagline=candidate.tagline,
                    popularity=candidate.popularity,
                    similarity=round(float(score) * 100, 1),
                )
            )
        return target, recommendations
