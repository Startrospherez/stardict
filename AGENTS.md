# Nalin (นลิน)

# Pali Translator — บันทึกโปรเจกต์ (อ่านก่อนเริ่มงานทุกครั้ง)

## เป้าหมาย
แอพ **พจนานุกรมบาลี-ไทย** ส่วนตัว ดึงข้อมูลจากแอพ E-Tipitaka (ซึ่งเปิดช้า) มาทำเป็น
เครื่องมือค้นที่เปิดเร็ว ใช้ส่วนตัว + เผื่อต่อยอด/แบ่งปันในอนาคต

## ข้อจำกัด/หลักการ (สำคัญ)
- **ห้ามแก้ไฟล์ต้นฉบับในโฟลเดอร์ `E-Tipitaka/`** (โดยเฉพาะ `resources/*.sqlite`) — อ่าน/คัดลอกเท่านั้น
- เวอร์ชันบนเครื่องใช้ **Python มาตรฐานล้วน** ไม่ลง dependency เพิ่ม
- **terminal ของผู้ช่วยแสดงภาษาไทยไม่ได้** (เพี้ยนเป็น cp874) → เวลาจะตรวจผลภาษาไทย ให้เขียนลงไฟล์ JSON แล้ว Read หรือดูผ่าน browser preview แทนการ print
- ใช้ส่วนตัว/offline; เรื่องลิขสิทธิ์จัดการแล้ว แต่ผู้ใช้ **ยังไม่ตั้งใจโปรโมตสาธารณะ** อยากให้โตเองตามธรรมชาติแบบค่อยเป็นค่อยไป

## โครงสร้าง (ทุกอย่างอยู่ใน `PaliDict/`)
**2 เวอร์ชัน ใช้ตรรกะค้นหา/normalize เดียวกัน ผลเหมือนกัน:**
1. **เวอร์ชันเครื่อง (Python server)** — `PaliDict/เปิดพจนานุกรม.bat` → `server.py` (http.server พอร์ต 8765)
   อ่าน `pali_dict.sqlite` ทำ `/api/search`, เสิร์ฟ `index.html`, ฟอนต์, `/LICENSE` `/NOTICE`
2. **เวอร์ชันเว็บ/มือถือ (static PWA)** — โฟลเดอร์ `PaliDict/web/`
   ใช้ sql.js โหลด `dict.sqlite.gz` (คลายในเบราว์เซอร์ด้วย DecompressionStream) ค้นฝั่ง client ล้วน
   เป็น PWA (manifest+sw.js → ติดตั้งบนมือถือ + offline). ทดสอบ: `web/ทดสอบเว็บในเครื่อง.bat`
   วิธี deploy: `web/วิธีนำขึ้นเว็บ.md`

## สถาปัตยกรรม: ฟีเจอร์เสริมทำเป็น "โมดูลแยกไฟล์" (ผู้ใช้ขอ)
- ฟีเจอร์ใหม่หลังจากนี้ให้เขียนเป็นไฟล์แยก (`xxx.js` + `xxx.css`) **ไม่แตะ logic หลัก** (normalize/search/render)
  หน้าหลัก `index.html` แค่เพิ่ม 2 บรรทัด (`<link>` + `<script defer>`); ถอดออกได้ด้วยการลบ 2 บรรทัด
- จุดเชื่อมกับหน้าหลัก: ใช้ **MutationObserver** เฝ้า `#main` เพื่ออ่าน/แทรกปุ่มในการ์ดที่หน้าหลักสร้าง
  (ไม่ต้องแก้ฟังก์ชัน render), อ่านข้อมูลจาก DOM (`.hw`/`.content`/`.eng`/`.src`), อ่าน `#q`/`.tools`
- **ห่อโมดูลด้วย IIFE เสมอ** — เพราะ classic `<script>` หลายไฟล์แชร์ global lexical scope กัน
  ถ้าประกาศ `const $`/`q`/`main` ระดับบนสุดจะชนกับสคริปต์หลัก (SyntaxError)
- **โมดูลที่มีแล้ว (อยู่ครบทั้ง 2 เวอร์ชัน — ไฟล์เหมือนกันเป๊ะ):**
  - `notebook.js`+`notebook.css` = สมุดคำศัพท์ (⭐Favorites/📝Notes ต่อคำ/🕘History/💾Export-Import JSON)
    localStorage keys: `pali_fav` `pali_notes` `pali_hist`. ปุ่ม 📓 ในแถบ `.tools`
  - `glossary.js`+`glossary.css` = ป้ายประเภทคำ + tooltip (แทนที่ pos-badge เดิม). badge เฉพาะ token
    POS/ไวยากรณ์ "ในวงเล็บ" + เทียบ tag_norm เป๊ะ (STRICT: วงเล็บมี token นอก whitelist แม้ตัวเดียว → ไม่แตะ),
    **ลงเฉพาะการ์ดที่ `.src` = ฉบับภูมิพโลภิกขุ** (เช็ก `.src` มี "ภูมิพโลภิกขุ"), hover/focus → tooltip คำเต็ม,
    สวิตช์ 🏷️ เปิด/ปิด key `pali_glossary`. เพศแยกสี: ปุํ→g-m(ฟ้า), อิต→g-f(ชมพู), นปุํ→g-n(เขียว).
    **tagid เพศกลาง = `นปุํ` (มีนิคหิต)**: TSV row จัด `นปุํ., นปุ.` (variant แรกมีนิคหิต→label "นปุํ."+tagid "นปุํ"); glossary.js `T_NPU='นปุํ'`.
    เพศชาย `ปุํ` มีแค่ 8 คำ (เนื้อหาส่วนใหญ่เขียน `ปุ.` ซึ่งชนคัมภีร์ ปุคฺคลปญฺญตฺติ → STRICT ไม่ badge)
    **ไฮไลต์ราก √ (ในโมดูลเดียวกัน, คุมด้วยปุ่ม 🏷️ เดียวกัน):** regex `ROOT=/√\s*[^\s,;()/.]+/g` →
    ห่อ `<span class="groot">` (น้ำตาล bold). **ไม่ gate source** (√ scope=both, มี 1971 แถวทุกสำนัก, ภูมิพโลฯ 43).
    **สำคัญ: ในเนื้อหาเขียน `√ พุธฺ` มี space หลัง √** จึงต้องมี `\s*` (ไม่งั้นไม่จับ). `processEl` ทำ badge(ภูมิพโลฯ)+√(ทุก source) ใน rewrite เดียว
    **badge null-source (POS+เพศ บน row source=NULL ~24,552/39,460):** gate = card **ไม่มี `.src`** (cardHTML: `r.source?...:''`);
    ข้อมูลจาก `window.PALI_ABBREV_NULL`+`window.PALI_NULL_SYMS` (จาก **`abbreviations-null.tsv` แยกไฟล์** — กฎแยกต่อ dict).
    **anchored matching** (ต่างจากภูมิพโลฯ ที่ gate วงเล็บ): ฟอร์แมต A `NPAREN_LEAD=/^(\s*)\(...\)/` วงเล็บนำหน้า content (dedup tag; **ตัดวงเล็บทิ้ง** badge เป็น pill เปล่า "ปุํ." เหมือน format B — badgeHTML รับ param `paren` ไว้แต่ไม่ส่ง),
    ฟอร์แมต B `NULL_RE` = ตัวย่อหัวความหมาย (`^` หรือหลัง `\n`+เลขข้อ ๑.๒.) longest-match จาก NSYMS. tagid เพศ = `ปุํ/อิต/นปุํ`
    (TSV variants[0] เขียนมีนิคหิตให้ตรง T_PUM/T_IT/T_NPU → สีฟ้า/ชมพู/เขียว). variants: `ปุํ.,ปุ.,ป.`=ชาย / `นปุํ.,นปุ.,นป.`=กลาง / `อิต.`=หญิง / `วิ.,ค.`=คุณ / `ก.วิ.`=adv / `กิต.` / `อัพ.,อ.,นิบาต` / `ไตรลิงค์`.
    **bare `ก.` ตัดทิ้ง** (กำกวม: สลับ verb "มี เป็น" กับ noun "ความโกรธ"); ตัด ~7k แถวไม่มี marker (ไม่มีข้อมูล).
    **null badge มี `data-dict="null"` → hub.js เช็กแล้วไม่เปิด Hub** (tagid ซ้ำภูมิพโลฯ จะโชว์คำผิดสำนัก) — null = tooltip อย่างเดียว.
    glossary.js: `byTagNull` แยก tooltip ; `badgeHTML(def,dict)` ใส่ data-dict. **ปทานุกรม (มี .src) ไม่โดน** (แยกสำนัก ยังไม่ทำ)
  - `feedback.js`+`feedback.css` = ปุ่ม 💬 บนแถบ `.tools` → modal ส่งคำแนะนำพัฒนาแอพ. 4 ช่อง: หัวข้อ(optional, ว่าง→
    subject="คำแนะนำในการพัฒนาแอพ StarDict")/คำแนะนำ*(required)/ชื่อผู้ส่ง(optional)/ติดต่อกลับ(optional). IIFE.
    **ส่งแบบ AJAX POST '/' (Netlify Forms)** — ผู้ใช้ไม่ต้องเปิดหน้าเมล. ถ้า POST ไม่ ok (server local/offline/ไม่ใช่ Netlify)
    → **fallback เปิด mailto** ถึง chetphanu.sut@gmail.com. **web/index.html มี hidden `<form name="feedback" data-netlify>`**
    ให้ Netlify ตรวจพบตอน deploy (server version ไม่มี form นี้). **ต้องตั้งใน Netlify dashboard: Forms → notification email → chetphanu.sut@gmail.com (ครั้งเดียว)**
  - `hub.js`+`hub.css` = คลิก badge → overlay รวมคำทั้งหมดที่เป็นประเภทนั้น + ค้นในกลุ่ม (filter ด้วย search_key
    ใช้ `window.normalize` ถ้ามี/web, fallback เบาๆ/server) + คลิกคำ → set `#q`+dispatch input เด้งไปค้น.
    ใช้คลาส `.ghub-hidden` ของตัวเอง (ไม่พึ่ง global `.hidden`)
  - `tags-data.js` = ข้อมูล `window.PALI_ABBREV`(token→tag/label/meaning) + `window.PALI_POS_INDEX`(tag→members[[hw,search_key]])
    + **`window.PALI_ABBREV_NULL`+`window.PALI_NULL_SYMS`** (สำหรับ badge null-source).
    **auto-gen โดย `build_tags.py` จาก `abbreviations.tsv` + `abbreviations-null.tsv` — ห้ามแก้มือ**. ต้องโหลดก่อน glossary/hub (เรียง `<script defer>`)
  - **`abbreviations.tsv`** (ที่ root) = ตารางตัวย่อ/สัญลักษณ์ของ "ฉบับภูมิพโลภิกขุ" (symbol/category/lang_scope/meaning,
    333 แถว). **ใช้ควบคู่ฉบับภูมิพโลฯเท่านั้น**. 3 sections: 3.1 ตัวย่อไทย(scope th), 3.2 Titles of Books +
    3.3 General&Grammatical(scope en), สัญลักษณ์ √ * ° > ~ + (scope both, ยังไม่ทำ badge). category: pos/grammar
    = badge ได้ ; book/lang/note = tooltip อย่างเดียว(ยังไม่ทำ) ; แก้ TSV แล้วรัน `python PaliDict/build_tags.py` ใหม่
  - **`abbreviations-patanukrom.tsv`** (ที่ root) = ตัวย่อของ "ปทานุกรม บาลี-ไทย-อังกฤษ-สันสกฤต ฉบับกรมพระจันทบุรีนฤนาถ"
    (132 แถว, book refs ล้วน ไม่มี POS). **ผูก source `ปทานุกรม...` เท่านั้น — แยกไฟล์เด็ดขาด ห้ามรวม/ปนกับ abbreviations.tsv**
    (ผู้ใช้กำชับ: ตัวย่อแต่ละสำนัก/dict ใช้กับ dict ของตัวเอง). ยังไม่ wire เข้าแอป (รอเฟส tooltip คัมภีร์)
  - **`abbreviations-null.tsv`** (ที่ root, 8 แถว) = ตัวย่อ POS/เพศ ของ dict **source=NULL** (~39k แถว นอกตำรา 2 สำนัก).
    **แยกไฟล์เด็ดขาด** เช่นกัน. ใช้ anchored matching (ดู badge null-source ด้านบน). coverage 24,552 แถว (62%).
    แก้แล้วรัน `python PaliDict/build_tags.py` ใหม่ (build อ่าน TSV นี้ + print stats `NULL-src per-tag`)
  - **tag_norm() ต้องตรงกันเป๊ะ 2 ที่:** `build_tags.py` (Python) กับ `glossary.js` (JS) — ตัด space/จุด/marks/combining,
    **เก็บนิคหิต U+0E4D** เพื่อแยก `ปุํ`(เพศชาย POS) จาก `ปุ`(=ปุคฺคลปญฺญตฺติ คัมภีร์). PUA เทียบด้วย charCode
    (`0xF70F→ญ`, `0xF700/1/2→ฐ`) เพราะ editor ตัดอักขระ PUA ทิ้งถ้าเขียนเป็น literal
  - **เวลาแก้โมดูล ต้องแก้ทั้ง `web/xxx` และ `PaliDict/xxx` ให้ตรงกัน** (คัดลอกทับ); notebook.css มีกฎ
    `#nb-pane-*.hidden{display:none}` เองเพราะเวอร์ชัน server ไม่มี global `.hidden`
- **server.py เสิร์ฟ `.js`/`.css` แล้ว** (handler ใช้ `os.path.basename` กัน path traversal) — เพิ่มไฟล์โมดูลใหม่
  ในเวอร์ชัน server ไม่ต้องแก้ server.py อีก แค่วางไฟล์ใน `PaliDict/` + ใส่ `<link>`/`<script>` ใน index.html

## ความรู้เทคนิคสำคัญ (กว่าจะได้มายาก — อย่าลืม)
- พจนานุกรมที่ใช้: `E-Tipitaka/resources/p2t_dict_v5.sqlite` ตาราง `p2t` (66,752 แถว;
  คอลัมน์: headword[บาลีอักษรไทย], content[ไทย], roman, eng_content, source, +type/gender/vachana/viphat/category/read/note)
- **source มี 3 ค่า:** `null`=39,460 / `พจนานุกรม บาลี-ไทย-อังกฤษ ฉบับภูมิพโลภิกขุ`=16,308 / `ปทานุกรม บาลี-ไทย-อังกฤษ-สันสกฤต`=10,984.
  ตัวย่อจาก abbreviations.tsv **ใช้ได้เฉพาะ row ภูมิพโลฯ 16,308 เท่านั้น** (glossary gate ด้วย `.src`)
- **คอลัมน์ structured (type/gender/vachana/viphat/category/read/note) ว่างหมด** สำหรับ row ภูมิพโลฯ → POS ต้องดึงจาก text เอง
- **ตัวย่อในเนื้อหากระจายทั้งย่อหน้า ไม่ใช่แค่ในวงเล็บ** (เช่น "นาม. และ คุณ.", อ้างคัมภีร์ "วิมาน.807" "J vi.328");
  วิเคราะห์แล้ว: POS ที่อยู่ในวงเล็บ = match แม่น (คุณ. 90% อยู่ในวงเล็บ); ตัวย่อสั้นเช่น `ก.` ถ้า match แบบ substring/นอกวงเล็บ
  จะชนมั่ว (3816 hit) → **จึง badge เฉพาะ token ในวงเล็บ + เทียบเป๊ะ** (ยอมเสีย recall บางตัวเพื่อความแม่น)
- **PUA encoding (หัวใจของปัญหา):** บาลีบางตัวเก็บด้วยอักขระ Private Use Area ที่ฟอนต์ TF เรนเดอร์เป็นพยัญชนะ "ไม่มีเชิง":
  - `U+F70F = ญ` , `U+F700/F701/F702 = ฐ`
  - **`U+F71A` กำกวมในไฟล์ต้นทาง**: ถ้าตามด้วย ฐ-PUA หรือพยัญชนะ = พินทุ(ตัดทิ้ง); ถ้าตามด้วยสระนำ เ แ โ ใ ไ = ฐ
  - `U+F711/F718/F719/F71C` = เครื่องหมายประกอบ (ตัดทิ้ง)
- **`normalize()`** อยู่ใน `build_db.py` (Python) และมี **JS mirror ใน `web/index.html`** — ต้องตรงกันเสมอ:
  แปลง PUA→อักษรไทยปกติ + ตัดพินทุ/การันต์/นิคหิต/nbsp/zwsp + **ยุบ ฐ ที่ซ้อนกัน** → สร้างคอลัมน์ `search_key`
  เพื่อให้ผู้ใช้พิมพ์อักษรไทย/โรมันปกติแล้วค้นเจอคำที่เก็บด้วย PUA
- **แสดงผล:** ฝังฟอนต์ TF (`pali-font.ttf` = TF Chiangsaen) ใช้กับ `.hw`/`.content` เพื่อเรนเดอร์ PUA ตรงต้นฉบับ
- **บั๊กที่เคยแก้:** ค้น "สติปฏฺฐา" แล้ว "สติปฏฺฐานํ" หาย เพราะ F71A+F700 ถูกแมปเป็น ฐ สองตัว
  → แก้ด้วย F71A-ตามบริบท + ยุบ ฐ ซ้อน (แก้แล้ว). และลบ nbsp ในหัวศัพท์ตอนแสดงผล
- **ทำไมแอพเดิม E-Tipitaka ไม่เจอบั๊กนี้:** มันอยู่ในระบบเข้ารหัส PUA เดียวตลอด (ไม่แปลงเป็น Unicode มาตรฐาน)
  ความซับซ้อนของเราเกิดจากการ "แปลข้ามโลก" PUA→Unicode เพื่อให้พิมพ์ค้นปกติได้ + พกพาได้

## คำสั่งรัน/ทดสอบ
- สร้าง DB เครื่องใหม่: `python PaliDict/build_db.py`
- สร้าง DB เว็บใหม่ (เมื่อ DB เครื่องเปลี่ยน): `python PaliDict/web/build_web_assets.py`
- สร้าง tags-data.js ใหม่ (เมื่อแก้ `abbreviations.tsv`): `python PaliDict/build_tags.py`
  (เขียน tags-data.js ลงทั้ง PaliDict/ และ PaliDict/web/ ให้เอง; ต้อง run หลัง build_db.py เพราะอ่าน search_key)
- preview: `.Codex/launch.json` มี config `pali-dict`(8765) และ `pali-web`(8770)
- ก่อน start ให้ฆ่าโปรเซสที่ค้างพอร์ตก่อน (server.py ปิด allow_reuse_address กันพอร์ตซ้ำบน Windows แล้ว)
- ไฟล์ `.bat` ต้องใช้ข้อความ **อังกฤษล้วน** (cmd อ่าน UTF-8 ไทยในไฟล์ batch เพี้ยน)
- **สำคัญ — แก้ไฟล์ใน `web/` แล้วต้องบั๊ม cache เสมอ:** เวอร์ชันเว็บเป็น PWA ที่ `sw.js` ใช้ cache ชื่อ
  `pali-dict-vN`. ถ้าแก้ `index.html`/asset แล้ว **ไม่บั๊ม `CACHE` ใน `sw.js`** (vN→vN+1)
  เบราว์เซอร์/มือถืออาจยังเสิร์ฟไฟล์เก่าจาก cache (ทั้ง preview และหลัง deploy). `build_web_assets.py`
  **ไม่ได้บั๊มให้อัตโนมัติ** — ต้องแก้เลขเองทุกครั้งที่จะ deploy. (ปัจจุบัน **v28**; `index.html`/navigation
  ใน `sw.js` เป็น network-first แล้ว ส่วน DB/font/asset หนักยัง cache-first เพื่อ offline/เร็ว)
  เพิ่มไฟล์ใหม่ใน `web/` ต้องเพิ่มชื่อใน `ASSETS` ของ `sw.js` ด้วย (ไม่งั้น offline ไม่มีไฟล์นั้น)
  เวลาทดสอบใน preview ถ้ายังเห็นของเก่า ให้ unregister SW + `caches.delete` ก่อน reload

## สถานะ (เสร็จแล้ว — DONE)
- ทั้ง 2 เวอร์ชันทำงาน + ทดสอบผ่าน (ปญฺญา=60, นิพฺพาน, สติปฏฺฐา=3, มือถือ responsive, offline)
- LICENSE (Apache 2.0) + NOTICE + CREDITS.md + หน้า "เกี่ยวกับ"(ปุ่ม ⓘ) ครบทั้ง 2 เวอร์ชัน
  ให้เครดิตทั้งผู้พัฒนา (สุธี สุดประเสริฐ) และพจนานุกรมต้นฉบับ (ภูมิพโลภิกขุ, กรมพระจันทบุรีนฤนาถ, PED)
- **โหมดมืด + ปรับขนาดตัวอักษร (A−/A+)** ครบ 2 เวอร์ชัน (var `--fs`, `[data-theme=dark]`, จำใน localStorage,
  ตั้งธีมใน `<head>` กัน FOUC, `html{background}`+`body{min-height:100vh}` กันพื้นหลังดำตอนเลื่อน)
- **โมดูลสมุดคำศัพท์** (2 เวอร์ชัน): Favorites/Notes/History/Export-Import
- **โมดูล glossary + hub** (2 เวอร์ชัน, แทน pos-badge): badge POS/ไวยากรณ์ในวงเล็บ (เฉพาะภูมิพโลฯ) + tooltip คำเต็ม +
  คลิก→Hub รวมคำตามประเภท + ค้นในกลุ่ม. ขับเคลื่อนด้วย `abbreviations.tsv`→`build_tags.py`→`tags-data.js`.
  ทดสอบ 2 เวอร์ชันผ่าน (badge ถูก, gate leak=0, tooltip, hub อิต=1643/นปุ=2311 + filter + คลิกคำเด้งไปค้น, toggle)
- **UI 2-pane (list ซ้าย / ความหมายขวา)** ครบ 2 เวอร์ชัน — **แก้ render หลัก** (ไม่ใช่ module): body เป็น app-shell
  (`height:100%;display:flex;flex-direction:column;overflow:hidden`), `#results`=flex มี `#list`+`main#main`.
  `render()` สร้างรายการหัวศัพท์ใน `#list`, `showDetail(i)` ใส่ "การ์ดเดียว" (โครงเดิม `.hw/.content/.eng/.src`) ลง `#main`
  → **glossary/hub/notebook ที่เฝ้า `#main` ยังทำงานเหมือนเดิม**. Desktop: auto-select คำแรก. Mobile(≤720px): drill-down
  (list→แตะ→detail+`.show-detail`+ปุ่ม `.detail-back ←`). welcome/ไม่พบ = คลาส `#results.single` (โชว์ `#main` เต็ม ซ่อน list)
- **แก้ 🇬🇧→`<span class="eng-tag">EN</span>`** (2 เวอร์ชัน): regional-indicator emoji ไม่มี glyph บน Chrome/Edge Windows (โชว์ "GB")
- **แอพชื่อ StarDict** (จากฉายาผู้สร้าง สุตธโร: Suta พ้อง Star — สั่งสมสุตะแล้วเผยแผ่/ส่องแสง): h1=StarDict, sub="พจนานุกรม บาลี–ไทย",
  `<title>`/manifest name+short_name + **h1 หน้าหลัก + about modal** (มี `<img src=icon-192>` รูปแอพนำหน้า "StarDict") อัปแล้วทั้ง 2 เวอร์ชัน.
  NOTICE: เพิ่มอีเมลติดต่อท้ายไฟล์ "โปรดแจ้งรายละเอียดได้ที่ : chetphanu.sut@gmail.com" (2 ไฟล์ PaliDict/NOTICE + web/NOTICE)
- **Icon (PWA):** ต้นฉบับ `icon.png` ที่ root (2026×2040 ใบโพธิ์ทอง+ดาว+อักษร พ). gen ด้วย PIL (build-time, ไม่กระทบ server.py stdlib):
  center-crop จัตุรัส → `icon-192.png`/`icon-512.png`(any) + `icon-512-maskable.png`(logo 80% บนพื้นทอง กันข้อความ PALI โดนตัด) + `favicon-32.png`.
  เขียนลงทั้ง web/ และ PaliDict/. index.html เพิ่ม `<link rel="icon">`. **server.py เพิ่ม handler `.png`** (basename guard) ให้ favicon โหลดได้
- **โมดูล feedback (2 เวอร์ชัน):** ปุ่ม 💬 → ส่งคำแนะนำ. web=Netlify Forms (AJAX), server=mailto fallback. ทดสอบ server ผ่าน (modal/4 ช่อง/validation/fallback/0 error)

## ผลวิเคราะห์ข้อมูล: เครื่องหมายประเภทคำในวงเล็บ (สำคัญก่อนทำ POS-badge)
- สแกน content 66,752 แถว: 27,836 แถวมีวงเล็บ, โทเคนในวงเล็บไม่ซ้ำ ~18,189 แบบ
- **ยืนยันว่า "(X.)" ไม่ใช่ประเภทคำเสมอไป** → ห้ามแปลงแบบ generic ต้องใช้ **whitelist เท่านั้น**:
  - เป็นประเภทคำจริง: `ปุ.`(เพศชาย) `อิต.`(หญิง) `นปุ./นปุํ.`(กลาง) `คุณ.`(คุณศัพท์) `นาม.` `ก.วิ.`(adv)
    `อัพ.`(อัพยยศัพท์) `พหุ.` `ไตรลิงค์` และคู่ผสม `คุณ., นาม.` / `ปุ. นปุ.` ฯลฯ
  - **ไม่ใช่ประเภทคำ (false positive):** `ผ`(4322!) `ดูคำนี้` `เหมือนกัน` `อุปมา` คำไทยทั่วไป(น้ำ/งู/ช้าง/อาหาร)
    ตัวอักษร/ตัวเลขเดี่ยว(ก ข ค / 1 2 3) อ้างอิงคัมภีร์(`อจ. ๗`,`ชนก. ๒๕`) ชิ้นส่วนรูปศัพท์(`อน˚`,`–˚`)
  - **เครื่องหมายเพศมีหลาย encoding** (`นปุ.` มี ≥2 ไบต์แบบ, `นปْุ.`/`ปْุ.` มี combining ปน) → ต้อง normalize ก่อนเทียบ whitelist
- แนวทางปลอดภัย: whitelist + ไม่ทำลายข้อความเดิม(เก็บใน title) + ทำเป็น display layer/โมดูลแยก + มีสวิตช์ปิด

## Source control + Deploy
- **GitHub: `https://github.com/Startrospherez/stardict` (private repo, แยกจาก qoltools เด็ดขาด)**
  repo = โฟลเดอร์นี้ทั้งหมด แต่ใช้ **`.gitignore` แบบ allowlist** (deny-all `*` แล้วเปิดเฉพาะที่ต้องใช้: `PaliDict/**`,
  `abbreviations*.tsv`, `AGENTS.md`, `README.md`) — **กัน `E-Tipitaka/`(ต้นฉบับ, ห้ามแก้/ไม่เกี่ยวกับ deploy) +
  ไฟล์ส่วนตัว(รูปสแกน/.xlsx/.tmp/`__pycache__`/`.Codex/`) ไม่ขึ้น repo โดยอัตโนมัติ** — เพิ่มไฟล์ใหม่นอก allowlist
  ต้องเปิดใน `.gitignore` เองก่อน commit ถึงจะขึ้น (ปลอดภัยกว่า blocklist เพราะของใหม่ถูกกันไว้ก่อนโดย default)
  - workflow ปกติ: แก้ไฟล์ใน `PaliDict/` → `git add -A && git commit -m "..." && git push`
  - **StarDict เป็นแค่ "การ์ดลิงก์" บนหน้า qoltools (hub รวม tools)** — repo/dev คนละที่กันเด็ดขาด ไม่รวม code
- **Netlify เลิกใช้แล้ว** (เปลี่ยนเป็น GitHub Pages ผ่าน hub repo ข้างล่างนี้แทน) — **Feedback fallback เป็น mailto เสมอ**
  (ไม่มี Netlify Forms backend อีกแล้ว แต่โค้ด `feedback.js` เดิม catch POST ไม่ ok แล้ว fallback mailto โดยอัตโนมัติ
  ไม่ต้องแก้โค้ด). hidden `<form data-netlify>` ใน `web/index.html` เหลือไว้เฉยๆ ไม่กระทบ (ลบทิ้งได้แต่ไม่จำเป็น)
- **Deploy จริงไปทาง qoltools hub (repo คนละตัว, agent คนละ session คอย sync ให้):**
  hub = `https://github.com/Startrospherez/star` (Pages: **https://startrospherez.github.io/star/**),
  StarDict ขึ้นอยู่ที่ **https://startrospherez.github.io/star/pali-dict/** (copy มาจาก `PaliDict/web/` ของ repo นี้,
  ตัด build scripts/.bat/.md instructions ออกเพราะ deploy ไม่ต้องใช้). เพิ่มเป็น card ที่ 4 ในหน้า hub แล้ว
  - **stardict repo (ที่นี่) ยังเป็น source of truth สำหรับพัฒนา** — แก้ DB/ฟีเจอร์ใน `PaliDict/web/` ตามปกติ
    แล้ว **ส่ง cross-session message บอก agent ฝั่ง hub** (session ที่ดูแล `D:\Karn\2 Areas\Agents\Website Engineer
    helper`) ว่าอัปเดตแล้ว เขาจะ copy sync เข้า `pali-dict/` ใน star repo + push ให้เอง — ผู้ใช้ไม่ต้องทำอะไรเอง
  - ก่อนแจ้ง sync: ทำตามเช็คลิสต์ปกติให้ครบก่อน (บั๊ม `sw.js` CACHE v→v+1 ถ้าแก้ asset ใดใน `web/`, แก้ทั้ง `web/xxx`
    และ `PaliDict/xxx` ให้ตรงกัน) เพราะฝั่ง hub จะ copy ไฟล์ตรงไปทั้งโฟลเดอร์ ไม่รู้ context ว่าอะไรเปลี่ยน
  - ถ้าผู้ช่วย push ฝั่ง hub เอง ให้โฟกัสเฉพาะ StarDict: ก่อน commit/push ต้องตรวจ `git diff --stat` หรือ
    `git status --short` ให้ไฟล์ที่เกี่ยวกับงานอยู่ใต้ `pali-dict/` เท่านั้น (ยกเว้นเอกสาร repo ที่ผู้ใช้ขอชัดเจน).
    ก่อน push ต้องตรวจ `git log --oneline origin/<branch>..HEAD` ด้วย; ถ้ามี commit ที่ค้างอยู่และแตะ module อื่น
    เช่น `tools/`, `assets/`, `index.html` หน้า hub หลัก, หรือ Mindmap/ScratchPad/Relationship/Abhidhamma ให้หยุดและถามผู้ใช้ก่อน
    ห้าม push รวมไปกับงาน StarDict โดยพลการ. หลัง commit ให้ตรวจ `git show --name-only HEAD` ว่าไม่ได้แตะ module อื่นโดยไม่ตั้งใจ
  - `AGENTS.md` และ `CLAUDE.md` เป็นไฟล์เอกสาร/คำสั่งงานปกติของ repo: ควร track หรือ ignore ให้ชัดจน `git status`
    สะอาด ไม่ต้องรายงานผู้ใช้ทุกครั้งเพียงเพราะเป็น untracked noise; รายงานเฉพาะเมื่อมีการแก้จริงหรือเกี่ยวกับงาน

## ขั้นต่อไป (NEXT STEP)
- **UI 2-pane เฟส 2 (v11, แก้ render หลัก):** Desktop = แผงขวาเป็น "เอกสารเดียว" ทุกการ์ดเรียงต่อกัน (`.dsec[data-i]`)
  เลื่อนต่อเนื่องแบบ MS Word + ซ้ายเป็น outline คลิก→`jumpTo()` เลื่อนการ์ดมาบนสุด + scroll-spy ไฮไลต์ outline ตามตำแหน่ง.
  Mobile = drill-down เหมือนเดิม + เพิ่ม FAB `.detail-back-fab` มุมขวาล่าง (CSS `#results.show-detail ~ .detail-back-fab`).
  `paint()` เลือกโหมดตาม `isMobile()`; resize ข้ามเส้น 720px → `paint()` ใหม่.
- **คำแปล EN — ปุ่มเดียว global (v13, แก้ render หลัก):** ปุ่ม `#eng-toggle` ("EN") บนแถบ `.tools` (ข้าง A−/A+/🌙) คุมคำแปลอังกฤษ **ทุกการ์ด** ทีเดียว
  (เลิกใช้ปุ่มต่อการ์ดแบบเดิม `.eng-toggle`/`.eng-body`). EN **ซ่อน default** ประหยัดพื้นที่: CSS `.eng{display:none}` → `body.eng-on .eng{display:block}`;
  `.eng` ยังอยู่ใน DOM เสมอ (glossary/hub/notebook ที่อ่าน `.eng` ทำงานต่อ). cardHTML render `<div class="eng"><span class="eng-tag">EN</span>...</div>` (ไม่มีปุ่ม).
  state `engOn` จำใน localStorage `pali_eng` (1/0), ปุ่ม active = `.ctrlbtn.active` (พื้น `--accent`). **แก้ทั้ง 2 index.html** (web ใช้ `r.eng_content`, server ใช้ `r.eng`)
- **ทดสอบบนของจริง:** deploy v11 ขึ้น Netlify → เปิดคอมอีกเครื่อง + มือถือ
  (Add to Home Screen, ตัดเน็ตเช็ค offline, ลองปุ่ม 📓/🏷️ + แตะ badge ดู tooltip/hub + ลอง drill-down list→detail→← บนมือถือ)
- เวอร์ชัน server ทดสอบ live แล้ว (pali-dict 8765: list/detail/badge/hub/gate ผ่าน)
- **ปทานุกรม:** `abbreviations-patanukrom.tsv` เก็บไว้แล้ว (book refs ล้วน ไม่มี POS) — ยังไม่ wire (รอเฟส tooltip คัมภีร์)
- **ลิขสิทธิ์ฉบับภูมิพโลฯ: เคลียร์แล้ว** (ผู้ใช้ตรวจมูลนิธิแล้ว ใช้ได้ ไม่มีปัญหา — Credit ที่ทำไว้พอแล้ว)
- (เฟสต่อของ glossary/hub ที่ "ตั้งใจเลื่อนไว้") ทั้งหมดยัง **ไม่ทำ** เพราะเสี่ยง/รอยืนยัน:
  1. **badge ฝั่งอังกฤษ (en-gram: adj./m./nt./cp.)** — ตัวย่ออังกฤษอยู่นอกวงเล็บ inline (prep. ā ...) + สั้นชนง่าย → ยังไม่ทำ
  2. **tooltip ตัวย่อ book/lang** (เช่น hover "อ."→อฏฺฐกถา ตามที่ผู้ใช้ยกตัวอย่าง) — ต้อง detect citation inline ซึ่งรก/เสี่ยง
  3. **สัญลักษณ์ √ * ° > ~ +** (มีใน TSV scope=both แล้ว แต่ยังไม่ทำ detection; ระวัง `*` ชน markdown)
- (idea ต่อยอด) Smart Search (diacritics-insensitive), แปลทั้งประโยค, ค้นย้อนจากคำไทย, ขยาย whitelist
