"""CinePick — Dark cinematic Streamlit UI for the TMDB 5000 Movie Recommender."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List

import streamlit as st

from components.ui import (
    render_brand_header,
    render_empty_state,
    render_hero_banner,
    render_movie_grid,
    render_not_found_state,
)
from core.recommender import MovieMeta, MovieRecommender
from core.tmdb import TMDBDetails, fetch_movie_details, get_api_key, is_configured

BASE_DIR = Path(__file__).resolve().parent
CSS_PATH = BASE_DIR / "assets" / "styles.css"
QUICK_PICKS = [
    "Avatar",
    "Inception",
    "The Dark Knight",
    "Interstellar",
    "Pulp Fiction",
    "The Matrix",
]

st.set_page_config(
    page_title="CinePick — Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def _inject_css() -> None:
    if CSS_PATH.exists():
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading movie catalog & similarity matrix…")
def load_recommender() -> MovieRecommender:
    return MovieRecommender()


@st.cache_data(ttl=3600, show_spinner=False)
def cached_tmdb_details(movie_id: int, api_key: str) -> TMDBDetails:
    return fetch_movie_details(movie_id, api_key)


def _fetch_batch_details(movies: List[MovieMeta], api_key: str) -> Dict[int, TMDBDetails]:
    if not api_key:
        return {m.movie_id: TMDBDetails() for m in movies}
    results: Dict[int, TMDBDetails] = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {m.movie_id: pool.submit(cached_tmdb_details, m.movie_id, api_key) for m in movies}
        for movie_id, fut in futures.items():
            try:
                results[movie_id] = fut.result()
            except Exception:
                results[movie_id] = TMDBDetails(error="TMDB lookup failed.")
    return results


def _set_selected_movie(label: str) -> None:
    st.session_state["movie_query"] = label
    st.session_state["has_searched"] = True


def main() -> None:
    _inject_css()

    try:
        recommender = load_recommender()
    except FileNotFoundError as exc:
        st.error(f"Could not start CinePick: {exc}")
        st.stop()

    api_key = get_api_key()
    tmdb_ready = is_configured()

    st.markdown(render_brand_header(tmdb_ready, recommender.total_movies), unsafe_allow_html=True)

    # Search & Top-N controls
    col_search, col_slider = st.columns([3.2, 1.35], gap="large")
    with col_search:
        selected_query = st.selectbox(
            "Search for a movie",
            options=recommender.labels,
            index=None,
            key="movie_query",
            placeholder="Type a movie title (e.g. Inception, Avatar, Batman)…",
            accept_new_options=True,
            filter_mode="fuzzy",
            help="Pick from the autocomplete list or type any title to search.",
        )
    with col_slider:
        top_n = st.slider(
            "Top N recommendations",
            min_value=5,
            max_value=20,
            value=10,
            step=1,
            help="Choose how many similar movies to display (5–20).",
        )

    # Quick-pick starter chips
    st.markdown('<div class="cp-quick-label">Quick Picks</div>', unsafe_allow_html=True)
    quick_cols = st.columns(len(QUICK_PICKS), gap="small")
    for col, title in zip(quick_cols, QUICK_PICKS):
        resolved = recommender.resolve(title)
        if resolved is None:
            continue
        with col:
            st.button(
                title,
                key=f"qp_{resolved.movie_id}",
                use_container_width=True,
                on_click=_set_selected_movie,
                args=(resolved.label,),
            )

    query = (selected_query or "").strip()
    if not query:
        st.markdown(render_empty_state(), unsafe_allow_html=True)
        _render_footer(tmdb_ready)
        return

    with st.spinner("Finding similar movies…"):
        target, recs = recommender.recommend(query, top_n=top_n)

    if target is None:
        st.markdown(render_not_found_state(query), unsafe_allow_html=True)
        suggestions = recommender.suggest_similar_titles(query, limit=5)
        if suggestions:
            st.markdown('<div class="cp-quick-label">Did you mean?</div>', unsafe_allow_html=True)
            sug_cols = st.columns(len(suggestions), gap="small")
            for col, item in zip(sug_cols, suggestions):
                with col:
                    st.button(
                        item.label,
                        key=f"sug_{item.movie_id}",
                        use_container_width=True,
                        on_click=_set_selected_movie,
                        args=(item.label,),
                    )
        _render_footer(tmdb_ready)
        return

    with st.spinner("Loading posters & movie details…"):
        details_map = _fetch_batch_details([target, *recs], api_key if tmdb_ready else "")

    # Show subtle non-blocking notice if TMDB returned errors (e.g., bad key or offline)
    if tmdb_ready:
        first_error = next((d.error for d in details_map.values() if d.error), None)
        if first_error:
            st.warning(
                f"TMDB API unavailable ({first_error}). Showing styled placeholder posters and local catalog details instead.",
                icon="⚠️",
            )

    target_details = details_map.get(target.movie_id, TMDBDetails())
    st.markdown(render_hero_banner(target, target_details), unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="cp-section-heading">
          <h2 class="cp-section-title">Top {len(recs)} Similar Movies</h2>
          <span class="cp-section-count">Ranked by content similarity (genres, keywords, cast, director & overview)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    items = [(m, details_map.get(m.movie_id, TMDBDetails())) for m in recs]
    st.markdown(render_movie_grid(items), unsafe_allow_html=True)
    _render_footer(tmdb_ready)


def _render_footer(tmdb_ready: bool) -> None:
    poster_note = "Posters powered by TMDB API" if tmdb_ready else "Add TMDB_API_KEY in .env for live posters"
    st.markdown(
        f"""
        <footer class="cp-footer">
          <span>CinePick · Built on TMDB 5000 precomputed cosine similarity model</span>
          <span>{poster_note}</span>
        </footer>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
