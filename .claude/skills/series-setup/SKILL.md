---
name: series-setup
description: Run ONCE per webtoon series. Stage-gated setup that builds the series bible (concept, world, full story outline, character profiles + relationship graph, location bible with locked canonical prompts, style, cast reference-sheet prompts). Claude writes English image prompts; the user generates images externally.
---

# Series Setup

Run once to establish a new series. Work stage by stage. **After every stage, STOP and ask the user to review/approve before continuing.** If they request changes, revise that stage and re-ask.

## 0. Scaffold

Ask the user for a `slug` (e.g. `campus-rain`). Then run:

`python -m scripts.new_series <slug>`

This creates `series/<slug>/` from `templates/`. All later files live there.

## Stages (each ends with an approval gate)

- **A0 Series concept** → `series/<slug>/00_concept.md` — expand the user's seed deeply: logline, genre, themes, tone, audience, season arc & ending. 🔍
- **A1 World & lore bible** → `world.md` — setting, rules, factions, timeline. 🔍
- **A2 Series story outline** → `series_outline.md` — the WHOLE series episode-by-episode (short synopsis each) + overall arc + ending. This is the source every episode expands. 🔍
- **A3 Character profiles + relationship graph** → `characters/<char>.md` (one file per character: appearance/personality/voice/backstory/goal/arc + English prompt tokens) and `characters/relationships.json` (nodes/edges/history). Then run `python -m scripts.graph_render series/<slug>/characters/relationships.json` to produce `relationships.svg`. 🔍
- **A4 Location bible + canonical prompts** → `locations/<place>.md` for each key place: Thai locked details + an English `canonical_prompt`. Tell the user to generate a reference image per location and drop it in `refs/locations/`. 🔍 (lock locations)
- **A5 Style & mood board** → fill `style.md` including a fixed `style_suffix`. Write an English style prompt; user generates a sample. 🔍 (lock style)
- **A6 Cast reference sheets** → write `<char>.turnaround.prompt.md` and `<char>.expressions.prompt.md` (English) under `refs/characters/`. Have the user generate ONE character first, approve, then the rest. 🔍 (lock character look)
- **A7 Recurring outfits / props** → write prompt files under `refs/outfits/` and `refs/props/`; user generates. 🔍

## Rules

- Image prompts are **English**; everything narrative (story, dialogue, bibles) is **Thai**.
- Always append the series `style_suffix` to every image prompt.
- Never call an image API. Output prompts as `<name>.prompt.md` for the user to copy into their own image tool.
- **HTML review (เสมอ):** ทุกครั้งที่จะให้ผู้ใช้รีวิว/ตรวจทาน (ทุกสเตจ 🔍 และตอนจบ) ให้ render ไบเบิลเป็นไฟล์ HTML แยกแบบ self-contained ด้วย `python -m scripts.review_html series <slug>` แล้วบอก path (`series/<slug>/review.html`) ให้ผู้ใช้กดเปิดดู — อย่าวางเนื้อหายาวๆ ให้รีวิวในแชตอย่างเดียว

## Done

When A0–A7 are approved, the series bible is ready. Build the review HTML (`python -m scripts.review_html series <slug>`) and refresh the hub (`python -m scripts.dashboard`), give the user the `series/<slug>/review.html` path, then tell them to run the `episode` skill to produce episodes.
