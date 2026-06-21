---
name: episode
description: Run per episode of a webtoon series (the repeatable loop). Reads the series bible + continuity, then produces one episode's story, panel breakdown, and English prompts for fishbone storyboard, 3D blocking, backgrounds, and clothing/object refs; assembles a storyboard PDF for the user to draw and color by hand; then updates profiles, relationship graph, and continuity.
---

# Episode Loop

Produce one episode. Requires a series created by the `series-setup` skill. Work stage by stage; **STOP for review/approval after each stage.**

## 0. Scaffold

Ask which episode number `N` (and `slug` if multiple series). Run:

`python -m scripts.new_episode N --slug <slug>`

Creates `series/<slug>/episodes/epNN/` with `01_story.md`, `03_script.md`, `panels.json` (`[]`), and asset folders.

## Stages

- **B0 Load & plan** — read `continuity.md`, `characters/relationships.json`, `series_outline.md`, relevant `locations/*.md`. Summarize where the story stands and the plan for this episode. 🔍
- **B1 Story & plot** → `01_story.md` — expand this episode's entry from `series_outline.md` into a full synopsis + arc (adjust for continuity). 🔍
- **B2 Fishbone storyboard (ก้างปลา)** — write a rough beat→panel list with rough dialogue, and one rough-sketch English prompt per panel under `02_fishbone/<panel>.prompt.md` (loose, gestural — "rough pencil thumbnail storyboard sketch"). User generates/sketches. Lock composition & flow. 🔍
- **B3 Panel breakdown** → fill `03_script.md` AND write the structured `panels.json` (array of `{id, location, characters, camera, action, dialogue:[{speaker,text}], layout3d, background, refs}`). 🔍
- **B4 New assets** — for any new character/outfit/location this episode, write prompt files + update the relevant bible (`locations/<place>.md` gets a canonical_prompt). User generates. 🔍
- **B5 โครงร่าง 3D** — per panel write `layouts3d/<panel>.prompt.md`: blue/grayscale 3D-style figure blocking posed in the scene at the right perspective (a draw-over layer). Have the user generate a sample first, approve, then the rest. Reference each panel's `layout3d` path in `panels.json`. 🔍
- **B6 Backgrounds** — per scene write `backgrounds/<scene>.prompt.md` reusing the location's `canonical_prompt`. User generates; set each panel's `background` path. 🔍
- **B7 Clothing / object refs** — write prompt files under `refs/` for this episode's items. User generates. 🔍
- **B8 Assemble** — run:
  - `python -m scripts.collect_prompts series/<slug>/episodes/epNN`
  - *(optional auto-gen)* `python -m scripts.gen_images episode N --slug <slug>` → fills `backgrounds/` + `layouts3d/` with PNGs from the prompts (default `--backend pollinations`, free, no key; `--backend gemini` for character-consistent panels). Run BEFORE review_html/storyboard so they embed the images.
  - `python -m scripts.storyboard_pdf series/<slug>/episodes/epNN`
  - `python -m scripts.graph_render series/<slug>/characters/relationships.json -o series/<slug>/episodes/epNN/relationships.svg`
  - `python -m scripts.review_html episode N --slug <slug>` → builds `epNN/output/review.html` (self-contained, clickable; embeds any generated panel images)
  - `python -m scripts.dashboard` → refreshes the top-level `index.html` hub so the new episode shows up
  Output lands in `epNN/output/` + `epNN/prompts.md`.
- **B9 Draw (user)** — the user draws line/characters over the 3D blocking + backgrounds → `output/art/`.
- **B10 Color (user)** — the user colors → `output/colored/`.
- **B11 Update** — write back changes to `characters/<char>.md`, `characters/relationships.json` (then re-run `graph_render`), `continuity.md`, and `episodes.md`. The series bible has grown; the next episode loops back to B0.

## Rules

- Image prompts **English** + always append the series `style_suffix`; narrative/dialogue **Thai**.
- Never call an image API — prompts only; the user generates images.
- For consistency, every prompt should note which reference images the user should attach in their own tool.
- **HTML review (เสมอ):** ทุกครั้งที่จะให้ผู้ใช้รีวิว/ตรวจทาน (ทุกสเตจ 🔍 และตอน assemble) ให้ render เป็นไฟล์ HTML แยกแบบ self-contained ด้วย `python -m scripts.review_html episode N --slug <slug>` แล้วบอก path (`epNN/output/review.html`) ให้ผู้ใช้กดเปิดดู — อย่าวางเนื้อหายาวๆ ให้รีวิวในแชตอย่างเดียว
