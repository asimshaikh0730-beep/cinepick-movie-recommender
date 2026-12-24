---
title: CinePick Movie Recommender
emoji: 🎬
colorFrom: red
colorTo: gray
sdk: docker
app_port: 7860
---

# CinePick — Movie Recommender UI
# Live link:-
https://asimshaikh0730-beep-cinepick-movie-recommender-app-l1cpbt.streamlit.app

A dark, cinematic **Streamlit** interface for the content-based TMDB 5000 Movie Recommender (`movies.pickle` + `simlarity.joblib`), built without altering the underlying recommendation logic or model artifacts.

## Features
- **Dark cinematic theme** with custom responsive CSS grid, subtle red/obsidian atmosphere, and smooth card hover transitions
- **Fuzzy autocomplete search** across 4,805 movies (`Title (Year)`) plus quick-pick starter chips
- **Top N recommendations slider** (`5` to `20`, default `10`)
- **Hero spotlight banner** for the selected movie (poster, year, runtime, rating, genres, tagline, overview)
- **Live TMDB API integration** (optional via `.env`) with automatic fallback to custom inline SVG placeholder posters
- **Accessible & responsive** across desktop (5-column grid), tablet (3-column), and mobile (2-column) with proper contrast and poster `alt` text
- **Empty & error states** including close-match *"Did you mean?"* suggestions for unknown titles

## Project Structure
```text
├── app.py                  # Streamlit entry point & layout orchestration
├── core/
│   ├── recommender.py      # Read-only wrapper around movies.pickle, simlarity.joblib & CSV metadata
│   └── tmdb.py             # Optional TMDB API client (.env loader + graceful fallback)
├── components/
│   └── ui.py               # Compact HTML/SVG builders (header, hero, card grid, states)
├── assets/
│   └── styles.css          # Separate dark cinematic responsive stylesheet
├── .env.example            # Template for TMDB_API_KEY
├── requirements.txt        # Python dependencies
└── movies.ipynb / *.pickle / *.joblib / *.csv   # Original untouched model & data files
```

## How to Run
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the Streamlit app:
   ```bash
   streamlit run app.py
   ```
3. Open `http://localhost:8501` in your browser.

## How to Add Your TMDB API Key (Optional)
CinePick works out of the box with custom genre-themed SVG placeholder posters. To enable real high-resolution movie posters and backdrops:

1. Create a free account at [TMDB](https://www.themoviedb.org/settings/api) and generate an API key (v3 auth).
2. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
3. Set your key inside `.env`:
   ```env
   TMDB_API_KEY=your_actual_api_key_here
   ```
4. Restart `streamlit run app.py`. The status pill in the header will switch from **Placeholder Posters** to **TMDB Posters Live**.

## Deployment (Hugging Face Spaces — Docker SDK)

CinePick is configured to deploy directly to **Hugging Face Spaces** using Docker on port `7860`.

- **Space secret:** Add `TMDB_API_KEY` under **Settings → Variables and secrets** in your Space (never commit `.env`).
- **Model files via Git LFS:** `simlarity.joblib` (56.13 MB), `movies.pickle` (2.17 MB), and CSV files are tracked with Git LFS (`.gitattributes`).
- **Redeploy after changes:**
  ```bash
  git add .
  git commit -m "Describe your change"
  git push space main
  ```
- **Hugging Face Free Tier limits (CPU Basic):** 2 vCPU, 16 GB RAM, 50 GB disk, sleeps automatically after ~48 hours of inactivity (wakes on the next visit).

## Optional Future Improvements
- **Deduplicate source dataset rows** (e.g., duplicate `Batman (1989)` entries in `movies.pickle` can appear side by side for *The Dark Knight*)
- **Clickable recommendation cards** to pivot directly into a recommended movie's own similar-film list
- **Genre & release-year filter pills** to refine results within the top-N matches
- **Hybrid ranking option** combining cosine similarity with TMDB vote average / popularity weighting
- **Trailer modal & cast list** fetched from TMDB `/movie/{id}/videos` and `/credits` endpoints
- **Watchlist / favorites** persisted in browser session or local storage
