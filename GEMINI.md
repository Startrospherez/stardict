# โปรเจกต์: StarDict — พจนานุกรม บาลี–ไทย (`stardict`)

> **บ้านหลังเดียวจบ (Single Source of Truth)** ของแอปพจนานุกรมบาลี–ไทย **StarDict** สำหรับ **Chetphanu**
> - GitHub Repo (Public): `https://github.com/Startrospherez/stardict` (branch `master`)
> - เว็บใช้งานจริง (GitHub Pages): `https://startrospherez.github.io/stardict/` *(อัปเดตอัตโนมัติผ่าน GitHub Actions ทุกครั้งที่ push ไฟล์ใน `PaliDict/web/`)*
> - การเชื่อมกับ Hub `qoltools`: หน้า Hub ใช้แค่ **การ์ดลิงก์** ชี้มาที่เว็บนี้ (เหมือน `Abhidhamma3D`) — ไม่ต้องก๊อปไฟล์ข้ามไป `qoltools` อีกต่อไป
> - กฎกลางและสไตล์ส่วนตัวทั้งหมดอ้างอิงจาก `%USERPROFILE%\.gemini\config\GEMINI.md` (Repo `Me`)

---

## 1. กฎหลักของการพัฒนาและ Deploy

1. **จบที่ Repo `stardict` ที่เดียว:**
   - ทุกการแก้ไขโค้ด UI, โมดูลเสริม, ตารางตัวย่อ, ฟอนต์, ไอคอน หรือฐานข้อมูล ทำที่นี่แล้ว `git push` ขึ้น `master` — ระบบ GitHub Actions (`.github/workflows/deploy-pages.yml`) จะหยิบเฉพาะ **ไฟล์หน้าร้าน 22 ไฟล์** จาก `PaliDict/web/` ขึ้นเว็บให้อัตโนมัติ (ไม่เผยแพร่สคริปต์ build หรือไฟล์ `.bat`)
2. **ห้ามแตะไฟล์ต้นฉบับ `E-Tipitaka/`:** อ่านและคัดลอกมาสร้าง `pali_dict.sqlite` เท่านั้น ห้ามแก้ไขไฟล์ใน `E-Tipitaka/resources/`
3. **รักษา 2 เวอร์ชันให้ซิงก์ตรงกันเสมอ (`PaliDict/` ↔ `PaliDict/web/`):**
   - เมื่อแก้โมดูลแยกไฟล์ (`notebook.*`, `glossary.*`, `hub.*`, `feedback.*`), ไอคอน หรือไฟล์ลิขสิทธิ์ (`LICENSE`, `NOTICE`) ต้องอัปเดตให้ตรงกันทั้ง `PaliDict/` (เวอร์ชันเครื่อง) และ `PaliDict/web/` (เวอร์ชันเว็บ PWA)
   - ส่วน `tags-data.js` สคริปต์ `build_tags.py` จะเขียนลงทั้ง 2 โฟลเดอร์ให้อัตโนมัติ
4. **บั๊ม `CACHE` ใน `PaliDict/web/sw.js` ทุกครั้งที่แก้ไฟล์เว็บ:**
   - เมื่อแก้ไฟล์ใดๆ ใน `PaliDict/web/` ต้องเพิ่มเลขเวอร์ชัน `const CACHE = 'pali-dict-vN'` เป็น `vN+1` เสมอ (เพื่อให้เบราว์เซอร์/มือถือโหลดรุ่นใหม่ ไม่ค้าง Cache เก่า)
   - หากเพิ่มไฟล์หน้าร้านใหม่ ต้องเพิ่มชื่อไฟล์ทั้งในอาเรย์ `ASSETS` ของ `PaliDict/web/sw.js` และอาเรย์ `FILES` ใน `.github/workflows/deploy-pages.yml`
5. **`.gitignore` ใช้ระบบ Allowlist (`*`):**
   - ไฟล์ใหม่ที่อยู่นอก `PaliDict/` จะถูก ignore โดยอัตโนมัติ (เพื่อกันข้อมูลส่วนตัว/ไฟล์ต้นฉบับหลุดขึ้น Git) — หากเพิ่มไฟล์ระบบใหม่ที่ root ต้องเปิดสิทธิ์ใน `.gitignore` ด้วย

---

## 2. แผนที่ไฟล์ (File Map)

### A. ไฟล์ซอร์สและเครื่องมือผลิต (เก็บใน Repo — ไม่ถูกส่งขึ้นหน้าเว็บ)

| ตำแหน่ง | หน้าที่ |
| :--- | :--- |
| `abbreviations.tsv` | ตารางตัวย่อ/สัญลักษณ์ **ฉบับภูมิพโลภิกขุ** (อินพุตของ `build_tags.py` — ใช้เฉพาะสำนักนี้) |
| `abbreviations-null.tsv` | ตารางตัวย่อ POS/เพศ ของพจนานุกรม **`source IS NULL`** (แยกสำนักเด็ดขาด — อินพุตของ `build_tags.py`) |
| `abbreviations-patanukrom.tsv` | ตารางตัวย่อ **ปทานุกรมฯ กรมพระจันทบุรีนฤนาถ** (เก็บไว้รอเฟส tooltip คัมภีร์ — ยังไม่ wire) |
| `PaliDict/build_db.py` | คัดลอก `p2t_dict_v5.sqlite` (E-Tipitaka) → สร้าง `pali_dict.sqlite` + คอลัมน์ `search_key` (ถอดรหัส PUA) + Index |
| `PaliDict/build_tags.py` | สร้าง `tags-data.js` ลงทั้ง `PaliDict/` และ `PaliDict/web/` + สร้าง `_tags_summary.json` |
| `PaliDict/pali_dict.sqlite` | ฐานข้อมูลเต็ม (~40 MB) สำหรับเวอร์ชันเครื่อง และเป็นอินพุตให้ `web/build_web_assets.py` |
| `PaliDict/_tags_summary.json` | รายงานสรุปจำนวนคำแต่ละ tag ที่ได้จาก `build_tags.py` |
| `PaliDict/server.py`, `PaliDict/เปิดพจนานุกรม.bat`, `PaliDict/index.html` | เวอร์ชันเปิดบนเครื่องด้วย Python stdlib (`http://127.0.0.1:8765`) |
| `PaliDict/README.md`, `PaliDict/CREDITS.md` | เอกสารคู่มือและเครดิตแหล่งข้อมูล |
| `PaliDict/web/build_web_assets.py` | ย่อขนาด `pali_dict.sqlite` (ตัด index ที่ไม่ใช้ + `VACUUM`) → บีบอัดเป็น `dict.sqlite.gz` + คัดลอก `pali-font.ttf` |
| `PaliDict/web/build_icons.py` | สร้าง `icon-512-maskable.png` จาก `icon.png` (safe-zone สำหรับ Android Adaptive Icon) ลงทั้ง `web/` และ `PaliDict/` |
| `PaliDict/web/ทดสอบเว็บในเครื่อง.bat`, `PaliDict/web/วิธีนำขึ้นเว็บ.md` | สคริปต์ทดสอบ Static PWA ในเครื่อง (`:8770`) และคู่มือ deploy เดิม |
| `.github/workflows/deploy-pages.yml` | ระบบส่งไฟล์หน้าร้าน 22 ไฟล์ขึ้น GitHub Pages อัตโนมัติทุกครั้งที่ push |
| `GEMINI.md`, `.gitignore` | เอกสารควบคุม Repo และกฎ allowlist |

### B. ไฟล์หน้าร้าน 22 ไฟล์ (`PaliDict/web/` → ส่งขึ้น GitHub Pages อัตโนมัติ)

| กลุ่ม | รายชื่อไฟล์ |
| :--- | :--- |
| **ตัวแอป & ฐานข้อมูลเว็บ (5)** | `index.html`, `dict.sqlite.gz`, `sql-wasm.js`, `sql-wasm.wasm`, `pali-font.ttf` |
| **โมดูลเสริม & ข้อมูลแท็ก (9)** | `tags-data.js`, `notebook.js`, `notebook.css`, `glossary.js`, `glossary.css`, `hub.js`, `hub.css`, `feedback.js`, `feedback.css` |
| **PWA & ไอคอน (6)** | `manifest.webmanifest`, `sw.js`, `favicon-32.png`, `icon-192.png`, `icon-512.png`, `icon-512-maskable.png` |
| **ลิขสิทธิ์และเครดิต (2)** | `LICENSE`, `NOTICE` |

---

## 3. วิธีรัน Build และอัปเดตเว็บ (รันจาก Root ของ Repo `stardict`)

### ขั้นตอนสร้างฐานข้อมูลและแท็ก (ทำเมื่อซอร์สเปลี่ยน)
1. **สร้าง DB เครื่องใหม่** *(เมื่อ `p2t_dict_v5.sqlite` หรือตรรกะ `normalize()` เปลี่ยน)*:
   ```powershell
   python PaliDict/build_db.py
   ```
   > ต้องมีไฟล์ต้นฉบับ `p2t_dict_v5.sqlite` ที่ `../E-Tipitaka/resources/p2t_dict_v5.sqlite` หรือ `PaliDict/p2t_dict_v5.sqlite`
2. **สร้าง DB เว็บใหม่** *(เมื่อ `PaliDict/pali_dict.sqlite` เปลี่ยน)*:
   ```powershell
   python PaliDict/web/build_web_assets.py
   ```
   > ผลิต `PaliDict/web/dict.sqlite.gz` (~8.7 MB) และคัดลอก `pali-font.ttf`
3. **สร้าง `tags-data.js` ใหม่** *(เมื่อแก้ `abbreviations.tsv` หรือ `abbreviations-null.tsv` — รันหลัง `build_db.py` เสมอ)*:
   ```powershell
   python PaliDict/build_tags.py
   ```
   > เขียน `tags-data.js` ลงทั้ง `PaliDict/` และ `PaliDict/web/` ให้อัตโนมัติ (ห้ามแก้ `tags-data.js` ด้วยมือ)
4. **สร้าง Maskable Icon ใหม่** *(เมื่อเปลี่ยนไฟล์ต้นฉบับ `icon.png` ที่ root — ต้องมี Pillow)*:
   ```powershell
   python PaliDict/web/build_icons.py
   ```

### ขั้นตอนอัปเดตหน้าเว็บจริง
1. อัปเดต `CACHE` ใน `PaliDict/web/sw.js` (`pali-dict-vN` → `vN+1`) หากมีการแก้ไฟล์หน้าร้าน
2. ทดสอบในเครื่องให้เรียบร้อย (ดับเบิลคลิก `PaliDict/web/ทดสอบเว็บในเครื่อง.bat`)
3. Commit และ Push ขึ้น GitHub (`master`) — GitHub Actions จะอัปเดตหน้าเว็บ `https://startrospherez.github.io/stardict/` ให้อัตโนมัติภายใน ~1 นาที

---

## 4. สถาปัตยกรรมและข้อควรระวังทางเทคนิค

- **ฟีเจอร์เสริมเป็นโมดูลแยกไฟล์:** เขียนเป็น `xxx.js` + `xxx.css` ห่อด้วย **IIFE** เสมอ และใช้ `MutationObserver` เฝ้า `#main` เพื่อไม่แตะ core search/render ใน `index.html`
- **ฟังก์ชัน Normalize 2 คู่ที่ต้องตรงกันเป๊ะระหว่าง Python กับ JS:**
  - `normalize()` ใน `PaliDict/build_db.py` ↔ `PaliDict/web/index.html` (ถอดรหัส PUA `U+F70F→ญ`, `U+F700/1/2→ฐ`, จัดการ `U+F71A` ตามบริบท, ยุบ `ฐ` ซ้อน, ตัดพินทุ/นิคหิต)
  - `tag_norm()` ใน `PaliDict/build_tags.py` ↔ `glossary.js` (**คงนิคหิต `U+0E4D` ไว้** เพื่อแยก `ปุํ` ปุงลิงค์ ออกจาก `ปุ` คัมภีร์ปุคฺคลปญฺญตฺติ)
- **ตัวย่อแยกตามสำนักเด็ดขาด:** `abbreviations.tsv` ใช้กับฉบับภูมิพโลภิกขุเท่านั้น (strict match ในวงเล็บ), `abbreviations-null.tsv` ใช้กับแถว `source IS NULL` เท่านั้น (anchored match + tooltip อย่างเดียว ไม่เปิด Hub) — ห้ามนำมารวมกัน
- **ฟอนต์แสดงผล (`pali-font.ttf`):** ฟอนต์ TF สำหรับเรนเดอร์อักขระ PUA ของ E-Tipitaka ให้ตรงต้นฉบับ
- **ไฟล์ `.bat`:** ใช้ข้อความภาษาอังกฤษล้วนเพื่อเลี่ยงปัญหา code page บน Windows Command Prompt
