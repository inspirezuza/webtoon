# Webtoon Prompt & Reference Pipeline

This project helps create a multi-episode webtoon. Claude writes the story and **English image prompts**; the user generates images with their own AI tool and draws/colors by hand. **No image API is ever called.**

## How to use

- New series (run once): invoke the `series-setup` skill (stages A0–A7).
- Each episode (repeat): invoke the `episode` skill (stages B0–B11).

## Conventions

- Image prompts: **English**, saved as `<name>.prompt.md`, always end with the series `style_suffix`.
- Story / dialogue / bibles: **Thai**.
- Series data lives in `series/<slug>/`; it is a living bible updated every episode (profiles, `relationships.json`, `continuity.md`).
- Structured per-episode panel data is `panels.json`; `03_script.md` is its human-readable twin.

## Scripts (run from repo root)

- `python -m scripts.new_series <slug>` — scaffold a series
- `python -m scripts.new_episode <N> --slug <slug>` — scaffold an episode
- `python -m scripts.graph_render <relationships.json> [-o out.svg]` — relationship graph → SVG
- `python -m scripts.collect_prompts <episode_dir>` — gather `*.prompt.md` → `prompts.md`
- `python -m scripts.sheet <out.png> <img...> [--cols N]` — contact sheet
- `python -m scripts.storyboard_pdf <episode_dir>` — build `output/storyboard.pdf`
- `python -m scripts.dashboard` — build the top-level **index.html** hub (lists every series + episodes, links into each review.html; GitHub Pages-ready)
- `python -m scripts.review_html series <slug>` / `... episode <N> --slug <slug>` — render a self-contained **review.html** for the user to click and read
- `python -m scripts.gen_images episode <N> --slug <slug>` — **(opt-in)** auto-generate panel PNGs from `*.prompt.md`. Default `--backend pollinations` (free, no API key); `--backend gemini` needs `GEMINI_API_KEY`. Output PNGs embed into `review.html` automatically. Generated PNGs are git-ignored.
- `python -m scripts.fetch_fonts` — best-effort download of Noto Sans Thai (for PDF)

## Reviewing with the user

Whenever you present work for the user to review, render it as a **separate self-contained HTML file** (`scripts.review_html`) and give them the clickable path — don't dump long content into chat only.

## Tests

`python -m pytest`
