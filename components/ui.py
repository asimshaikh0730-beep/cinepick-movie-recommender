"""Reusable HTML component builders for the dark cinematic UI."""

from __future__ import annotations

import base64
import html
import textwrap
from typing import Iterable, List, Optional, Tuple

from core.recommender import MovieMeta
from core.tmdb import TMDBDetails

_GENRE_PALETTES = {
    "Action": ("#3a0d12", "#14080a", "#e50914"),
    "Adventure": ("#0d2638", "#0a1118", "#38bdf8"),
    "Animation": ("#2b1442", "#0f0918", "#a855f7"),
    "Comedy": ("#3d2b0a", "#141008", "#f59e0b"),
    "Crime": ("#2a1114", "#0e0809", "#f43f5e"),
    "Documentary": ("#0f2e24", "#08120f", "#10b981"),
    "Drama": ("#1f1c3a", "#0c0b16", "#818cf8"),
    "Family": ("#102d30", "#081214", "#2dd4bf"),
    "Fantasy": ("#2d1444", "#100918", "#c084fc"),
    "History": ("#362313", "#120d08", "#d97706"),
    "Horror": ("#330a0d", "#0c0506", "#dc2626"),
    "Music": ("#38132d", "#130910", "#ec4899"),
    "Mystery": ("#182236", "#090d16", "#60a5fa"),
    "Romance": ("#3d1226", "#14080e", "#fb7185"),
    "Science Fiction": ("#0a2838", "#071018", "#22d3ee"),
    "Thriller": ("#271722", "#0c090d", "#f97316"),
    "War": ("#2c2419", "#0f0d0a", "#a8a29e"),
    "Western": ("#3b2210", "#130b06", "#ea580c"),
}
_DEFAULT_PALETTE = ("#25151a", "#0e0b11", "#e50914")


def build_placeholder_poster_uri(title: str, year: str, genres: List[str]) -> str:
    """Create a crisp inline SVG poster data URI used when TMDB posters are unavailable."""
    primary_genre = genres[0] if genres else "Film"
    top_hex, bottom_hex, accent_hex = _GENRE_PALETTES.get(primary_genre, _DEFAULT_PALETTE)

    wrapped_lines = textwrap.wrap(title, width=14)[:3]
    if len(textwrap.wrap(title, width=14)) > 3 and wrapped_lines:
        wrapped_lines[-1] = wrapped_lines[-1].rstrip(" .,:;-") + "…"

    text_elements = []
    start_y = 215 - (len(wrapped_lines) - 1) * 17
    for idx, line in enumerate(wrapped_lines):
        esc_line = html.escape(line)
        text_elements.append(
            f'<text x="150" y="{start_y + idx * 34}" text-anchor="middle" '
            f'fill="#f5f5f7" font-family="Inter, Segoe UI, Arial, sans-serif" '
            f'font-size="26" font-weight="800" letter-spacing="-0.4">{esc_line}</text>'
        )

    esc_genre = html.escape(primary_genre.upper())
    esc_year = html.escape(year if year != "—" else "CLASSIC")
    initial = html.escape((title[:1] or "M").upper())

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 450" role="img" aria-label="{html.escape(title)} poster placeholder">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{top_hex}"/>
      <stop offset="100%" stop-color="{bottom_hex}"/>
    </linearGradient>
    <radialGradient id="glow" cx="50%" cy="22%" r="60%">
      <stop offset="0%" stop-color="{accent_hex}" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="{accent_hex}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="300" height="450" fill="url(#bg)"/>
  <rect width="300" height="450" fill="url(#glow)"/>
  <rect x="14" y="14" width="272" height="422" rx="10" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="1"/>
  <text x="150" y="132" text-anchor="middle" fill="{accent_hex}" fill-opacity="0.22" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="132" font-weight="900">{initial}</text>
  <rect x="118" y="156" width="64" height="3" rx="2" fill="{accent_hex}"/>
  {''.join(text_elements)}
  <text x="150" y="346" text-anchor="middle" fill="#c7c7d6" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="13" font-weight="600" letter-spacing="2.2">{esc_genre}</text>
  <text x="150" y="372" text-anchor="middle" fill="#9a9ab0" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="13" font-weight="500" letter-spacing="1.4">{esc_year}</text>
  <g transform="translate(110, 398)" fill="rgba(255,255,255,0.28)">
    <rect x="0" y="0" width="80" height="1" rx="0.5"/>
  </g>
</svg>"""
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def _compact_html(markup: str) -> str:
    """Strip indentation and blank lines so Streamlit's Markdown parser never breaks HTML blocks."""
    return "".join(line.strip() for line in markup.splitlines() if line.strip())


def render_brand_header(tmdb_ready: bool, total_movies: int) -> str:
    """Render the top cinematic header bar."""
    if tmdb_ready:
        status_html = (
            '<span class="cp-status cp-status--live" title="TMDB API key loaded from .env">'
            '<span class="cp-status-dot"></span>TMDB Posters Live</span>'
        )
    else:
        status_html = (
            '<span class="cp-status cp-status--fallback" title="Add TMDB_API_KEY to .env to enable live posters">'
            '<span class="cp-status-dot"></span>Placeholder Posters</span>'
        )

    return _compact_html(
        f"""
        <header class="cp-header">
          <div class="cp-brand">
            <span class="cp-logo-mark" aria-hidden="true"></span>
            <div>
              <div class="cp-logo-text">CINE<span class="cp-logo-accent">PICK</span></div>
              <div class="cp-logo-sub">Content-Based Movie Recommender · {total_movies:,} Titles</div>
            </div>
          </div>
          <div class="cp-header-meta">{status_html}</div>
        </header>
        """
    )


def render_hero_banner(movie: MovieMeta, tmdb: TMDBDetails) -> str:
    """Render the spotlight banner for the currently selected movie."""
    poster_src = tmdb.poster_url or build_placeholder_poster_uri(movie.title, movie.year, movie.genres)
    display_year = tmdb.release_year or movie.year
    display_rating = tmdb.rating if tmdb.rating is not None else movie.rating
    overview = tmdb.overview or movie.overview or "No synopsis available in the local catalog."

    meta_parts: List[str] = []
    if display_year != "—":
        meta_parts.append(f'<span class="cp-meta-item">{html.escape(display_year)}</span>')
    if movie.runtime:
        hrs, mins = divmod(movie.runtime, 60)
        runtime_str = f"{hrs}h {mins}m" if hrs else f"{mins}m"
        meta_parts.append(f'<span class="cp-meta-item">{runtime_str}</span>')
    if display_rating is not None:
        meta_parts.append(
            f'<span class="cp-meta-item cp-meta-rating">★ {display_rating:.1f}'
            f'<span class="cp-rating-denom">/10</span></span>'
        )

    genre_pills = "".join(
        f'<span class="cp-pill">{html.escape(g)}</span>' for g in movie.genres[:4]
    )
    tagline_html = (
        f'<p class="cp-hero-tagline">“{html.escape(movie.tagline)}”</p>'
        if movie.tagline
        else ""
    )

    backdrop_style = ""
    if tmdb.backdrop_url:
        safe_bg = html.escape(tmdb.backdrop_url, quote=True)
        backdrop_style = (
            f' style="background-image: linear-gradient(90deg, rgba(11,11,15,0.96) 0%, '
            f'rgba(11,11,15,0.88) 55%, rgba(11,11,15,0.68) 100%), url(\'{safe_bg}\');"'
        )

    esc_title = html.escape(movie.title)
    esc_overview = html.escape(overview)

    return _compact_html(
        f"""
        <section class="cp-hero"{backdrop_style} aria-label="Selected movie details">
          <div class="cp-hero-poster-wrap">
            <img class="cp-hero-poster" src="{poster_src}" alt="{esc_title} movie poster" loading="lazy" />
          </div>
          <div class="cp-hero-content">
            <div class="cp-hero-eyebrow">Because you picked</div>
            <h2 class="cp-hero-title">{esc_title}</h2>
            <div class="cp-hero-meta">{''.join(meta_parts)}</div>
            <div class="cp-pill-row">{genre_pills}</div>
            {tagline_html}
            <p class="cp-hero-overview">{esc_overview}</p>
          </div>
        </section>
        """
    )


def render_movie_grid(items: Iterable[Tuple[MovieMeta, TMDBDetails]]) -> str:
    """Render the responsive CSS Grid of recommended movie cards."""
    cards_html: List[str] = []
    for rank, (movie, tmdb) in enumerate(items, start=1):
        poster_src = tmdb.poster_url or build_placeholder_poster_uri(movie.title, movie.year, movie.genres)
        display_year = tmdb.release_year or movie.year
        display_rating = tmdb.rating if tmdb.rating is not None else movie.rating
        rating_html = (
            f'<span class="cp-card-rating" aria-label="Rating {display_rating:.1f} out of 10">★ {display_rating:.1f}</span>'
            if display_rating is not None
            else '<span class="cp-card-rating cp-card-rating--na">NR</span>'
        )
        match_html = (
            f'<span class="cp-match-badge" title="Cosine similarity score">{movie.similarity:.0f}% match</span>'
            if movie.similarity is not None
            else ""
        )
        genre_chips = "".join(
            f'<span class="cp-chip">{html.escape(g)}</span>' for g in movie.genres[:2]
        ) or '<span class="cp-chip">Film</span>'

        esc_title = html.escape(movie.title)
        esc_year = html.escape(display_year)
        alt_text = html.escape(f"{movie.title} ({display_year}) movie poster")
        tooltip = html.escape((tmdb.overview or movie.overview or movie.title)[:240])

        cards_html.append(
            _compact_html(
                f"""
                <article class="cp-card" role="listitem" title="{tooltip}">
                  <div class="cp-card-media">
                    <img class="cp-card-img" src="{poster_src}" alt="{alt_text}" loading="lazy" />
                    <div class="cp-card-overlay"></div>
                    <span class="cp-rank-badge" aria-label="Recommendation rank {rank}">#{rank}</span>
                    {match_html}
                  </div>
                  <div class="cp-card-body">
                    <h3 class="cp-card-title">{esc_title}</h3>
                    <div class="cp-card-meta">
                      <span class="cp-card-year">{esc_year}</span>
                      <span class="cp-dot" aria-hidden="true">·</span>
                      {rating_html}
                    </div>
                    <div class="cp-chip-row">{genre_chips}</div>
                  </div>
                </article>
                """
            )
        )

    return f'<div class="cp-grid" role="list">{"".join(cards_html)}</div>'


def render_empty_state() -> str:
    """Render a clean onboarding empty state when no movie is selected yet."""
    return _compact_html(
        """
        <section class="cp-state-card" aria-label="Search prompt">
          <div class="cp-state-icon" aria-hidden="true">🎬</div>
          <h2 class="cp-state-title">Find your next favorite film</h2>
          <p class="cp-state-copy">Search or select any movie from the 4,805-title catalog above, or click one of the quick picks to discover similar films instantly.</p>
        </section>
        """
    )


def render_not_found_state(query: str) -> str:
    """Render an accessible error state for unknown movie queries."""
    esc_query = html.escape(query.strip())
    return _compact_html(
        f"""
        <section class="cp-state-card cp-state-card--error" role="alert" aria-live="polite">
          <div class="cp-state-icon" aria-hidden="true">🔍</div>
          <h2 class="cp-state-title">Movie not found: “{esc_query}”</h2>
          <p class="cp-state-copy">That title isn’t in our local TMDB 5000 dataset. Check your spelling, pick a title from the autocomplete dropdown, or try one of the close matches below.</p>
        </section>
        """
    )
