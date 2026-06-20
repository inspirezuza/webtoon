# Webtoon Prompt & Reference Pipeline — Design Spec

- วันที่: 2026-06-20
- สถานะ: design (รออนุมัติก่อนทำ implementation plan)
- เอกสารคู่กัน (เวอร์ชัน HTML สำหรับดูใน preview): `docs/webtoon-workflow-design.html`

---

## 1. เป้าหมาย

สร้าง workflow ผ่าน Claude Code สำหรับผลิต webtoon แบบครบวงจรและทำได้ **หลายตอนต่อเนื่อง** โดย:

- **Claude** คิดเรื่อง + เขียน **prompt ภาพละเอียด** ให้ทุกชิ้นงาน
- **ผู้ใช้** เอา prompt ไป gen ภาพกับ AI ตัวอื่นที่มีอยู่เอง (ไม่ใช้ API → ไม่มีค่าใช้จ่ายฝั่ง workflow), แล้ว **วาดและลงสี webtoon เอง**
- ภาพที่ gen ทั้งหมดเป็น **reference** (สถานที่, ตัวละคร, เสื้อผ้า, สิ่งของ, โครงร่าง) ไม่ใช่หน้าสำเร็จ

## 2. การตัดสินใจหลัก (สรุปจากการ brainstorm)

| หัวข้อ | การตัดสินใจ |
|---|---|
| บทบาท Claude | คิดเรื่อง + เขียน prompt; ไม่ gen ภาพเอง |
| การ gen ภาพ | ผู้ใช้ก็อป prompt ไป gen เองด้วยเครื่องมือที่มี (Midjourney/SD/Gemini/ฯลฯ) — ไม่เรียก API |
| บทบาทภาพ AI | reference เท่านั้น (ไม่ใช่หน้า webtoon สำเร็จ) |
| ใครวาด + ลงสี | ผู้ใช้ทำเองทั้งหมด |
| โหมดทำงาน | stage-gated — หยุดให้ผู้ใช้รีวิว/อนุมัติทุก stage |
| ที่มาเนื้อเรื่อง | ผู้ใช้ให้ seed → Claude ขยายแบบคิดลึก |
| เนื้อเรื่องจาก Setup | ได้ **full series outline** (synopsis ต่อตอน + arc รวม + ปลายทาง); รายละเอียดต่อ panel ทำในแต่ละตอน |
| ภาษา | prompt ภาพ = **อังกฤษ**; เนื้อเรื่อง/บทพูด/profile/เอกสาร = **ไทย** |
| ความต่อเนื่องหลายตอน | series bible กลาง + `continuity.md` ส่งต่อข้ามตอน |
| ผลลัพธ์ต่อตอน | ชุด prompt ทุกชิ้น + reference pack (ภาพที่ผู้ใช้ gen) + `storyboard.pdf` |
| สถาปัตยกรรม | A+C — Skill + Scripts + Folder convention; subagent ใช้เขียน prompt หลาย panel ขนาน (optional) |

## 3. สถาปัตยกรรม

แบ่งงานตามจุดแข็ง:

- **Claude (สร้างสรรค์/ข้อความ):** concept, world, character profile, location bible, script, และ **เขียน prompt ภาพทั้งหมด (อังกฤษ)**
- **ผู้ใช้ (มือ):** gen ภาพจาก prompt, วาดเส้น, ลงสี
- **Python scripts (deterministic):** ประกอบ `storyboard.pdf`, contact sheet, และ render relationship graph เป็น SVG

ทุก stage บันทึกเป็นไฟล์ → เปิดดู/รีวิว/แก้ทีละจุดได้

### แยกเป็น 2 workflow (แตกกิ่งจากรากเดียว)

- **Workflow 1 — Series Setup** (รันครั้งเดียวต่อซีรีส์): สร้าง series bible + คลัง reference + relationship graph เริ่มต้น
- **Workflow 2 — Episode Loop** (รันซ้ำทุกตอน): ดึง series bible + continuity มาใช้ → ผลิตตอน → เขียนกลับเข้า bible → วนตอนถัดไป

ราก = `series/<slug>/` (series bible) ที่ทั้งสอง workflow ใช้ร่วมกัน

## 4. Workflow 1 — Series Setup (stages)

แต่ละ stage จบด้วย gate ให้ผู้ใช้อนุมัติก่อนไปต่อ (revise = วนแก้ stage นั้น)

- **A0 Series concept** *(คิดลึก)* — Claude ขยาย seed: logline, แนว, ธีม, โทน, กลุ่มเป้าหมาย, โครงซีซัน/ปลายทาง → `00_concept.md`
- **A1 World & lore bible** — ฉากโลก, กติกา/ระบบ, ฝ่าย/องค์กร, ไทม์ไลน์ → `world.md`
- **A2 Series story outline** *(คิดลึก)* — Claude เขียน **โครงเรื่องทั้งซีรีส์แบบตอนต่อตอน**: synopsis ย่อต่อตอน + arc รวม + ปลายทาง → `series_outline.md` (เป็นต้นทางให้ทุกตอนใน loop ขยาย)
- **A3 Character profiles + relationship graph** — profile ละเอียดต่อตัว + กราฟความสัมพันธ์เริ่มต้น (อิงจาก outline) → `characters/`
- **A4 Location bible + canonical prompt** — Claude เขียน profile ละเอียด + **canonical prompt (อังกฤษ)** ต่อสถานที่/ห้องสำคัญที่เรื่องต้องใช้ → ผู้ใช้ gen ภาพ ref วางกลับ → `locations/<place>.md`
- **A5 Style & mood board** — Claude เขียน style prompt (เส้น/สี/โทน/อิทธิพล) → ผู้ใช้ gen ตัวอย่าง → **ล็อกสไตล์กลาง** → `style.md`
- **A6 Cast reference sheets** — Claude เขียน prompt turnaround + ชีตสีหน้า ต่อตัว → ผู้ใช้ gen (ลอง 1 ตัว → approve → ที่เหลือ) → **ล็อกหน้าตัวละคร** → `refs/characters/`
- **A7 Recurring outfits / props** — Claude เขียน prompt → ผู้ใช้ gen → `refs/outfits/`, `refs/props/`

## 5. Workflow 2 — Episode Loop (stages)

ลำดับ production ตามที่ผู้ใช้ต้องการ: ก้างปลา → (breakdown) → โครงร่าง 3D → ฉากหลัง → เสื้อผ้า/สิ่งของ → ผู้ใช้วาด → ลงสี

- **B0 Load & plan** — Claude อ่าน `continuity.md` + relationship graph + bible → วาง beat ของตอนให้ต่อเนื่อง
- **B1 Episode story & plot** — ขยาย entry ของตอนนี้จาก `series_outline.md` ให้เป็น synopsis + arc เต็มของตอน (ปรับตาม continuity ล่าสุด) → `01_story.md`
- **B2 Fishbone storyboard (ก้างปลา)** — Claude วาง beat→panel + บทพูดคร่าวๆ + เขียน prompt สเก็ตช์หยาบ (เส้นหวัดๆ แบบ reference รูปที่ 2) → ผู้ใช้ gen/ร่าง → `02_fishbone/`
- **B3 Panel breakdown (ละเอียด)** — ขยายก้างปลาที่ approve → ต่อ panel: สถานที่ (อ้าง bible), ตัวละคร, แอ็กชัน, มุมกล้อง, บทพูดสุดท้าย → `03_script.md`
- **B4 New assets** — ตัวละคร/ชุด/สถานที่ใหม่ของตอน → Claude เขียน prompt + เขียนเข้า bible (สถานที่ใหม่ได้ canonical prompt) → ผู้ใช้ gen
- **B5 โครงร่าง 3D** — Claude เขียน prompt ฟิกเกอร์ท่าทางเชิง 3D (โทนน้ำเงิน/เกรย์ ในฉากตาม perspective แบบ reference รูปที่ 1) → ผู้ใช้ gen เป็นเลเยอร์รองวาด (sample → approve → ที่เหลือ) → `layouts3d/`
- **B6 ฉากหลัง (backgrounds)** — Claude เขียน prompt ต่อฉาก โดยอ้าง canonical prompt ของสถานที่ → ผู้ใช้ gen → `backgrounds/`
- **B7 เสื้อผ้า / สิ่งของ reference** — Claude เขียน prompt → ผู้ใช้ gen → `refs/`
- **B8 Assemble** — scripts รวม prompt + ภาพที่ผู้ใช้ gen + script → `output/reference_pack/` + `output/storyboard.pdf` (ต่อ panel: โครงร่าง 3D + ฉากหลัง + ref ที่ใช้ + บทพูด)
- **B9 นักวาดวาดเอง** *(ผู้ใช้)* — วาด line/ตัวละครทับโครงร่าง 3D + ฉากหลัง → `output/art/`
- **B10 ลงสี** *(ผู้ใช้)* — ลงสี/แสงเงา → `output/colored/`
- **B11 Update** — เขียนกลับ character profiles + relationship graph + `continuity.md` + `episodes.md` → พร้อมตอนถัดไป (loop กลับ B0)

## 6. ฟีเจอร์เด่น

### 6.1 ตัวละคร = living profile + relationship graph

- profile ต่อตัว (`characters/<char>.md`): หน้าตา (ล็อก), บุคลิก, เสียง/วิธีพูด, ปูมหลัง, เป้าหมาย, character arc — **อัปเดตทุกตอน** ใน B11
- relationship graph (`characters/relationships.json`): node = ตัวละคร, edge = ความสัมพันธ์ + สถานะ + ความเข้ม + `since_ep`, พร้อม `history` ของการเปลี่ยนแปลง
- `graph_render.py` render เป็น **SVG** (`characters/relationships.svg` เวอร์ชันล่าสุด + snapshot ต่อตอนที่ `episodes/epNN/relationships.svg`)

ตัวอย่างโครงสร้าง:

```json
{
  "nodes": ["mira", "ken", "prof_arin"],
  "edges": [
    {"from":"mira","to":"ken","type":"rival→friend","status":"warming","since_ep":3},
    {"from":"mira","to":"prof_arin","type":"mentor","status":"trust","since_ep":1}
  ],
  "history": [{"ep":3,"change":"mira & ken: rival → friend หลังเหตุการณ์ห้องสมุด"}]
}
```

### 6.2 สถานที่ reproducible — canonical prompt

- แต่ละสถานที่/ห้องมี `locations/<place>.md`: profile รายละเอียดล็อก + **canonical_prompt (อังกฤษ)** + รายการ `ref_images`
- กลับไปฉากเดิม → ใช้ canonical prompt เดิม + แนบภาพ ref เดิม → ได้ detail เดิม
- ตัวอย่าง (ตัวอย่างประกอบ ไม่ใช่ข้อมูลจริง):

```
ชื่อ: ห้องสมุดกลาง มหาวิทยาลัย
canonical_prompt: "vast 3-floor university library, warm oak shelves,
  green banker lamps, tall arched windows, second-floor balcony, ..."
ref_images: [refs/locations/uni_library_wide.png, refs/locations/uni_library_desk.png]
รายละเอียดล็อก: ผนังอิฐแดง, นาฬิกาเหนือประตูใหญ่, โต๊ะไม้ 12 ตัว ...
```

## 7. กลยุทธ์ Consistency

ไม่มี API จึงแนบ ref อัตโนมัติไม่ได้ → คุม consistency ด้วย:

1. **canonical prompt ที่ละเอียดและล็อก** (สถานที่/ตัวละคร) — จุดแข็งของ Claude
2. **style suffix ตายตัว** ต่อท้ายทุก prompt เพื่อล็อกลุค
3. **โน้ตในแต่ละ prompt** บอกให้ผู้ใช้แนบภาพ ref ที่เกี่ยวข้องเข้าเครื่อง gen เอง (ถ้าเครื่องรองรับ image reference / img2img / character reference)
4. **continuity** ของเนื้อเรื่องผ่าน profile + relationship graph + `continuity.md`

## 8. โครงสร้างโฟลเดอร์

```
webtoon/
├── CLAUDE.md  config.json            # ไม่มี .env / ไม่ต้องมี API key
├── scripts/
│   ├── graph_render.py               # relationship graph → SVG
│   ├── storyboard_pdf.py             # รวม prompt + ภาพ + script → PDF
│   ├── sheet.py                      # ประกอบ contact/character sheet
│   └── lib/                          # ฟอนต์, util ที่ใช้ร่วม
├── assets/fonts/                     # Noto Sans Thai (สำหรับ PDF)
└── series/<series-slug>/             # ราก / คลังกลางที่มีชีวิต
    ├── 00_concept.md  world.md  series_outline.md  style.md
    ├── characters/
    │   ├── <char>.md                 # living profile (อัปเดตทุกตอน)
    │   ├── relationships.json        # relationship graph
    │   └── relationships.svg         # กราฟ render ล่าสุด
    ├── locations/
    │   └── <place>.md                # profile + canonical prompt + ref
    ├── continuity.md  episodes.md
    ├── refs/{style/, characters/, outfits/, locations/, props/}   # ภาพที่ผู้ใช้ gen
    └── episodes/ep01/
        ├── 01_story.md  03_script.md
        ├── 02_fishbone/              # <panel>.prompt.md + สเก็ตช์
        ├── layouts3d/                # <panel>.prompt.md + ภาพ 3D
        ├── backgrounds/              # <scene>.prompt.md + ภาพ
        ├── refs/                     # prompt + ภาพ เสื้อผ้า/สิ่งของ
        ├── prompts.md                # รวม prompt ทั้งตอน (ก็อปง่าย)
        ├── relationships.svg         # snapshot กราฟ ณ ตอนนี้
        └── output/
            ├── reference_pack/  storyboard.pdf     # scripts ประกอบให้
            └── art/  colored/                      # ผู้ใช้วาด/ลงสี
```

### File convention

ทุก asset ที่ต้อง gen มีไฟล์ `<name>.prompt.md` (prompt อังกฤษ ก็อปไป gen) คู่กับภาพที่ผู้ใช้ gen แล้ววางกลับ เช่น `panel_003.prompt.md` + `panel_003.png` และมี `prompts.md` รวม prompt ทั้งตอนไว้ก็อปง่าย

## 9. Tech stack

- **ไม่ต้องมี API key** — ภาพ gen ด้วยเครื่องมือของผู้ใช้
- **Python 3.14 + Pillow 12.2** (ติดตั้งแล้วในเครื่อง) — ประกอบ `storyboard.pdf`, contact sheet, และ render SVG graph
- prompt เป็น plain markdown (อังกฤษ)
- 2 skill/runbook: `series-setup` และ `episode`
- ขนาด/สัดส่วนภาพและ default อื่นๆ เก็บใน `config.json`; เอกสาร/บทพูด ภาษาไทย

## 10. config.json (ร่างเนื้อหา)

```
{
  "series_slug": "<slug>",
  "language": { "narrative": "th", "prompt": "en" },
  "image_defaults": { "panel": "1024x1536", "sheet": "1024x1024" },
  "style_suffix": "<ต่อท้ายทุก prompt เพื่อล็อกลุค>",
  "fonts": { "thai": "assets/fonts/NotoSansThai-Regular.ttf" }
}
```

## 11. ขอบเขต (YAGNI / นอกขอบเขต)

- ไม่เรียก image-gen API ใดๆ (ตัดออกตามที่ตกลง)
- ไม่ซ้อน speech bubble / ไม่ stitch หน้า / ไม่ผลิตหน้า webtoon สำเร็จ — ผู้ใช้วาด/ลงสีเอง
- ไม่ทำ 3D model จริง (โครงร่าง 3D = ภาพ reference สไตล์ 3D ที่ผู้ใช้ gen ไม่ใช่โมเดลหมุนได้)
- ไม่มีระบบ publish/เผยแพร่อัตโนมัติ

## 12. รายการที่ยังเปิดอยู่ (ตัดสินตอนทำ plan)

- รูปแบบ exact ของ `storyboard.pdf` (เลย์เอาต์ต่อหน้า/ต่อ panel)
- ไลบรารีสร้าง SVG graph (เขียนเองด้วย string template เทียบกับใช้ graphviz)
- โครงสร้าง schema ของ `<char>.md` และ `<place>.md` แบบละเอียด (frontmatter เทียบกับ markdown ล้วน)
- repo ยังไม่ได้ init git — จะ init ตอนเริ่ม implement หรือไม่
```
