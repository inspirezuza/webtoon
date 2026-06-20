# Webtoon Prompt & Reference Pipeline

Workflow ผ่าน **Claude Code** สำหรับสร้าง webtoon แบบครบวงจรและทำได้หลายตอนต่อเนื่อง

แนวคิดหลัก: **Claude คิดเรื่อง + เขียน prompt ภาพ (อังกฤษ) ให้ทุกชิ้น → คุณเอา prompt ไป gen ภาพกับ AI ตัวไหนก็ได้เอง → แล้ววาด/ลงสี webtoon เอง** ภาพ AI ทั้งหมดเป็นแค่ **reference** (โครงร่าง 3D, ฉากหลัง, ตัวละคร, เสื้อผ้า, สิ่งของ) ไม่ใช่หน้าสำเร็จ

> ✅ **ไม่เรียก image API เลย** — ไม่มีค่าใช้จ่ายฝั่ง workflow

---

## สิ่งที่ต้องมี

- **Claude Code** (เปิดโปรเจกต์นี้)
- **Python 3.14 + Pillow** (ติดตั้งแล้ว) — ใช้ประกอบ storyboard PDF / contact sheet / relationship graph SVG
- **เครื่อง gen ภาพของคุณเอง** — Midjourney, Stable Diffusion, Gemini, ฯลฯ (อันไหนก็ได้ที่คุณถนัด)
- ฟอนต์ไทยสำหรับ PDF — โหลดครั้งเดียวด้วย `python -m scripts.fetch_fonts` (ถ้าโหลดไม่ได้ ให้วาง `NotoSansThai-Regular.ttf` ไว้ที่ `assets/fonts/` เอง)

ไม่ต้องมี API key ใดๆ

---

## เริ่มใช้งานเร็ว (Quick Start)

1. **สร้างซีรีส์ (ทำครั้งเดียว)** — ใน Claude Code เรียก:
   ```
   /series-setup
   ```
   แล้วบอก seed ไอเดียของคุณ (เช่น "นักศึกษาปี 1 ค้นพบว่าหอสมุดเก่ามีประตูข้ามเวลา") Claude จะพาทำทีละ stage มีจุดให้คุณรีวิว/อนุมัติทุกช่วง

2. **ทำตอน (วนทำทุกตอน)** — เมื่อ series bible นิ่งแล้ว เรียก:
   ```
   /episode
   ```
   บอกหมายเลขตอน Claude จะพาทำตั้งแต่ story → ก้างปลา → โครงร่าง 3D → ฉากหลัง → reference จนถึง storyboard.pdf ที่คุณเอาไปวาดต่อ

3. **gen ภาพ + วาด + ลงสี** — ระหว่างทาง Claude จะเขียนไฟล์ `*.prompt.md` ให้ คุณก็อป prompt ไป gen ภาพ แล้ววางภาพกลับในโฟลเดอร์ที่ระบุ จากนั้นวาด/ลงสีเอง

---

## สอง workflow

### 1. `series-setup` — รันครั้งเดียว (สร้าง series bible)

| Stage | ทำอะไร |
|---|---|
| **A0** Series concept | ขยาย seed: logline, แนว, ธีม, โทน, กลุ่มเป้าหมาย, ปลายทาง |
| **A1** World & lore | ฉากโลก, กติกา, ฝ่าย, ไทม์ไลน์ |
| **A2** Series story outline | **โครงเรื่องทั้งซีรีส์แบบตอนต่อตอน** + arc + ปลายทาง |
| **A3** Characters + graph | profile ละเอียดต่อตัว + relationship graph เริ่มต้น |
| **A4** Location bible | profile + **canonical prompt** ต่อสถานที่ (regenerate ฉากเดิมได้เหมือนเดิม) |
| **A5** Style & mood board | ล็อกสไตล์กลาง (style_suffix) |
| **A6** Cast reference sheets | prompt turnaround + สีหน้า ต่อตัว |
| **A7** Outfits / props | prompt เสื้อผ้า/สิ่งของที่ใช้ซ้ำ |

### 2. `episode` — รันทุกตอน (วนซ้ำ)

| Stage | ทำอะไร |
|---|---|
| **B0** Load & plan | อ่าน continuity + graph + bible แล้ววาง beat ของตอน |
| **B1** Story & plot | ขยายตอนนี้จาก `series_outline.md` |
| **B2** ก้างปลา (fishbone) | prompt สเก็ตช์หยาบ ล็อกการไหลของช่อง |
| **B3** Panel breakdown | รายละเอียดต่อ panel + `panels.json` |
| **B4** New assets | ตัวละคร/ชุด/สถานที่ใหม่ → เขียนเข้า bible |
| **B5** โครงร่าง 3D | prompt ฟิกเกอร์ blocking 3D เป็นเลเยอร์รองวาด |
| **B6** ฉากหลัง | prompt จาก canonical prompt ของสถานที่ |
| **B7** เสื้อผ้า/สิ่งของ | prompt ref ของตอน |
| **B8** Assemble | รวมเป็น reference pack + `storyboard.pdf` |
| **B9** วาด | **คุณ** วาดทับโครงร่าง 3D + ฉากหลัง |
| **B10** ลงสี | **คุณ** ลงสี/แสงเงา |
| **B11** Update | เขียนกลับ profile + graph + continuity → พร้อมตอนถัดไป |

ทุก stage มี **gate** ให้คุณรีวิว/อนุมัติก่อนไปต่อ (ไม่โอเค = วนแก้ stage นั้น)

---

## โครงสร้างโฟลเดอร์

```
webtoon/
├── CLAUDE.md  README.md  config.json
├── scripts/                     # เครื่องมือ Python
├── templates/                   # แม่แบบ markdown ของ bible/ตอน
├── assets/fonts/                # ฟอนต์ไทย (สำหรับ PDF)
└── series/<slug>/               # คลังกลางของซีรีส์ (โตขึ้นทุกตอน)
    ├── 00_concept.md  world.md  series_outline.md  style.md
    ├── characters/{<char>.md, relationships.json, relationships.svg}
    ├── locations/<place>.md     # profile + canonical prompt + ref
    ├── continuity.md  episodes.md
    ├── refs/{style,characters,outfits,locations,props}/   # ภาพที่คุณ gen
    └── episodes/ep01/
        ├── 01_story.md  03_script.md  panels.json  prompts.md
        ├── 02_fishbone/  layouts3d/  backgrounds/  refs/    # prompt + ภาพ
        └── output/{reference_pack/, storyboard.pdf, art/, colored/}
```

**File convention:** ทุก asset มีไฟล์ `<name>.prompt.md` (prompt ก็อปไป gen) คู่กับภาพที่คุณ gen แล้ววางกลับ เช่น `panel_003.prompt.md` + `panel_003.png`

---

## คำสั่ง Python (รันจาก root ของโปรเจกต์)

```bash
python -m scripts.new_series <slug>            # สร้างซีรีส์ใหม่
python -m scripts.new_episode <N> --slug <slug>  # สร้างตอนใหม่
python -m scripts.graph_render <relationships.json> [-o out.svg]  # graph → SVG
python -m scripts.collect_prompts <episode_dir>  # รวม *.prompt.md → prompts.md
python -m scripts.sheet <out.png> <img...> [--cols N]  # contact sheet
python -m scripts.storyboard_pdf <episode_dir>   # สร้าง output/storyboard.pdf
python -m scripts.fetch_fonts                    # โหลดฟอนต์ไทย (ครั้งเดียว)
```

> ปกติไม่ต้องรันเอง — skill `series-setup`/`episode` เรียกให้อัตโนมัติในแต่ละ stage

---

## เคล็ดลับ (consistency)

- **ตัวอักษรในภาษา:** prompt ภาพ = **อังกฤษ** เสมอ, เนื้อเรื่อง/บทพูด/bible = **ไทย**
- ทุก prompt ต่อท้ายด้วย **`style_suffix`** (กำหนดใน `config.json` / `style.md`) เพื่อล็อกลุค
- ไม่มี API แนบ ref อัตโนมัติ → เวลา gen ให้ **แนบภาพ ref** (ตัวละคร/สถานที่) เข้าเครื่อง gen ของคุณเอง ถ้ารองรับ image reference / img2img
- **กลับไปฉากเดิม** ใช้ `canonical_prompt` + ภาพ ref เดิมจาก `locations/<place>.md` → ได้ detail เหมือนเดิม
- **relationship graph** อัปเดตทุกจบตอน แล้ว render เป็น SVG ดูภาพรวมความสัมพันธ์ได้

---

## ทดสอบ

```bash
python -m pytest
```

---

## เอกสารเพิ่มเติม

- [CLAUDE.md](CLAUDE.md) — สรุปสำหรับ Claude
- [Design spec](docs/superpowers/specs/2026-06-20-webtoon-workflow-design.md)
- [Implementation plan](docs/superpowers/plans/2026-06-20-webtoon-prompt-reference-pipeline.md)
- [ไฟล์ดีไซน์ HTML (flow ภาพ)](docs/webtoon-workflow-design.html)
