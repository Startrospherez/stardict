# -*- coding: utf-8 -*-
"""
สร้างข้อมูลสำหรับโมดูล glossary + hub (ป้ายประเภทคำ + tooltip + หน้ารวมคำ)

อินพุต:
  - ../abbreviations.tsv         ตารางตัวย่อ (symbol / category / lang_scope / meaning)
  - pali_dict.sqlite            ฐานข้อมูลแอพ (คัดลอกจากต้นฉบับ มี search_key แล้ว)

เอาต์พุต (เขียนลงทั้ง PaliDict/ และ PaliDict/web/):
  - abbrev.json     แผนที่ token(normalize) -> {tag,label,meaning,cat}  สำหรับ badge+tooltip
  - pos_index.json  { tagid: {label,meaning,cat,members:[headword,...]} }  สำหรับ Hub

หลักการสำคัญ (ตรงกับที่วิเคราะห์ข้อมูลจริง):
  - badge เฉพาะ POS/ไวยากรณ์ ภาษาไทย ที่อยู่ "ในวงเล็บ" เท่านั้น และเทียบ token แบบเป๊ะ
    (ไม่ใช่ substring) — เพราะ ก. ฯลฯ ถ้า match แบบ substring จะชนมั่ว
  - ลงเฉพาะ row ที่ source = ฉบับภูมิพโลภิกขุ เท่านั้น (ข้อกำหนดผู้ใช้)
  - tag_normalize ต้องเหมือนกับ glossary.js เป๊ะ ไม่งั้น Hub กับ badge ไม่ตรงกัน

รัน:  python build_tags.py   (รันหลัง build_db.py)
"""
import os
import re
import json
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
TSV = os.path.join(HERE, "..", "abbreviations.tsv")
NULL_TSV = os.path.join(HERE, "..", "abbreviations-null.tsv")   # ตัวย่อของ dict source=NULL (แยกไฟล์)
APP_DB = os.path.join(HERE, "pali_dict.sqlite")
OUT_DIRS = [HERE, os.path.join(HERE, "web")]

SRC_BHUMIPALO = "พจนานุกรม บาลี-ไทย-อังกฤษ ฉบับภูมิพโลภิกขุ"

# --- PUA -> อักษรไทยปกติ (เหมือน build_db.py) ---
PUA_TO_THAI = {chr(0xF70F): "ญ", chr(0xF700): "ฐ", chr(0xF701): "ฐ", chr(0xF702): "ฐ"}

# อักขระที่ตัดทิ้งตอนทำ tag key — กำหนดด้วย code point กันอักขระพิเศษเพี้ยน
#   ตัด: ช่องว่าง/จุด/แท็บ nbsp zwsp, สัญลักษณ์ประกอบ, PUA marks, พินทุ/การันต์/วรรณยุกต์ไทย
#   เก็บ: นิคหิต U+0E4D เพื่อแยก ปุํ (ปุงลิงค์) ออกจาก ปุ (ปุคฺคลปญฺญตฺติ)
#   เพิ่มเติม: ตัด combining ขยะ U+0300-036F และ U+0640-065F ใน tag_norm() ตรงๆ
_REMOVE_SET = set(" \t.") | {
    chr(0x00A0),  # nbsp
    chr(0x200B),  # zwsp
    chr(0x00B7),  # ·
    chr(0x00B0),  # °
    chr(0x02DA),  # ˚
    chr(0x2013),  # –
    chr(0x2014),  # —
    chr(0x2019),  # ’
    chr(0x2026),  # …
    chr(0xF711), chr(0xF718), chr(0xF719), chr(0xF71C),  # PUA marks
    chr(0x0E3A),  # พินทุ
    chr(0x0E4C),  # การันต์
    chr(0x0E47), chr(0x0E48), chr(0x0E49), chr(0x0E4A), chr(0x0E4B),  # ไม้ไต่คู้/วรรณยุกต์
}


def tag_norm(s: str) -> str:
    """normalize เฉพาะสำหรับเทียบ tag — ต้องตรงกับ glossary.js เป๊ะ"""
    if not s:
        return ""
    out = []
    for ch in s:
        repl = PUA_TO_THAI.get(ch)
        if repl is not None:
            out.append(repl)
            continue
        o = ord(ch)
        if ch in _REMOVE_SET or (0x0300 <= o <= 0x036F) or (0x0640 <= o <= 0x065F):
            continue
        out.append(ch)
    return "".join(out).strip().lower()


def load_tsv(path=TSV):
    rows = []
    with open(path, encoding="utf-8") as f:
        f.readline()  # header
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            parts = line.split("\t")
            if len(parts) < 4:
                continue
            rows.append({"symbol": parts[0], "cat": parts[1],
                         "scope": parts[2], "meaning": parts[3]})
    return rows


def build_null():
    """ตัวย่อของ dict source=NULL — ตรรกะ anchored (วงเล็บหัว content / ตัวย่อหัวความหมาย)
    คนละไฟล์/คนละ dict กับภูมิพโลฯ (กฎผู้ใช้: ตัวย่อแต่ละสำนักใช้กับสำนักตัวเอง)
    คืน: abbrev(map tag_norm->def) + syms([raw_symbol, tagid] เรียงยาว->สั้นเพื่อ longest-match)"""
    rows = [r for r in load_tsv(NULL_TSV)
            if r["cat"] in ("pos", "grammar") and r["scope"] == "th"]
    abbrev, syms = {}, []
    for r in rows:
        variants = [v.strip() for v in r["symbol"].split(",") if v.strip()]
        if not variants:
            continue
        tagid = tag_norm(variants[0])
        if not tagid:
            continue
        label = variants[0]
        for v in variants:
            key = tag_norm(v)
            if key:
                abbrev[key] = {"tag": tagid, "label": label,
                               "meaning": r["meaning"], "cat": r["cat"]}
            syms.append([v, tagid])
    syms.sort(key=lambda p: len(tag_norm(p[0])), reverse=True)   # longest-match ก่อน
    return abbrev, syms


def null_stats(abbrev, syms):
    """นับ coverage บน row source=NULL (mirror ตรรกะ glossary.js) — สำหรับตรวจ ไม่เขียนไฟล์"""
    from collections import Counter
    pats = []
    for v, _ in syms:
        p = re.sub(r"\s+", "", v)
        p = re.escape(p).replace(r"\.", r"\.\s*")
        pats.append(p)
    sym_re = re.compile("(^|\n)([ \t]*(?:[๑๒๓๔๕๖๗๘๙0-9]+[.)][ \t]*)?)(" + "|".join(pats) + ")")
    paren_re = re.compile(r"^\s*\(([^()]{1,40})\)")
    split_re = re.compile(r"[,\s/;]+")
    con = sqlite3.connect(APP_DB)
    cur = con.cursor()
    cur.execute("SELECT content FROM p2t WHERE source IS NULL")
    cnt, rows_hit, total = Counter(), 0, 0
    for (ct,) in cur.fetchall():
        total += 1
        if not ct:
            continue
        tags = set()
        m = paren_re.match(ct)
        if m:
            toks = [x for x in split_re.split(m.group(1)) if x.strip()]
            keys = [tag_norm(x) for x in toks]
            if toks and all(k in abbrev for k in keys):
                for k in keys:
                    tags.add(abbrev[k]["tag"])
        for mm in sym_re.finditer(ct):
            d = abbrev.get(tag_norm(mm.group(3)))
            if d:
                tags.add(d["tag"])
        if tags:
            rows_hit += 1
        for t in tags:
            cnt[t] += 1
    con.close()
    return total, rows_hit, cnt


def build():
    tsv = load_tsv()
    # whitelist สำหรับ badge: POS + ไวยากรณ์ ภาษาไทยเท่านั้น (ไฟล์นี้ = ภูมิพโลฯ ล้วน)
    badge_rows = [r for r in tsv if r["cat"] in ("pos", "grammar") and r["scope"] == "th"]

    abbrev = {}   # tag_norm(variant) -> {tag,label,meaning,cat}
    tags = {}     # tagid -> {label,meaning,cat}
    for r in badge_rows:
        variants = [v.strip() for v in r["symbol"].split(",") if v.strip()]
        if not variants:
            continue
        tagid = tag_norm(variants[0])
        if not tagid:
            continue
        label = variants[0]
        tags.setdefault(tagid, {"label": label, "meaning": r["meaning"], "cat": r["cat"]})
        for v in variants:
            key = tag_norm(v)
            if key:
                abbrev[key] = {"tag": tagid, "label": label,
                               "meaning": r["meaning"], "cat": r["cat"]}

    # --- scan ฐานข้อมูล: เฉพาะ ภูมิพโลฯ, จับ token ในวงเล็บ ---
    paren_re = re.compile(r"\(([^()]+)\)")
    split_re = re.compile(r"[,\s/;]+")
    con = sqlite3.connect(APP_DB)
    cur = con.cursor()
    # ดึง search_key ด้วย เพื่อให้ Hub กรองคำในกลุ่มได้ (headword เก็บ PUA ผู้ใช้พิมพ์ไทยปกติ)
    has_sk = "search_key" in [r[1] for r in cur.execute("PRAGMA table_info(p2t)")]
    sk_col = "search_key" if has_sk else "''"
    cur.execute("SELECT headword, content, %s FROM p2t WHERE source=?" % sk_col,
                (SRC_BHUMIPALO,))
    index = {t: {"label": tags[t]["label"], "meaning": tags[t]["meaning"],
                 "cat": tags[t]["cat"], "members": []} for t in tags}
    seen = {t: set() for t in tags}
    for hw, content, sk in cur.fetchall():
        if not content:
            continue
        found = set()
        for m in paren_re.finditer(content):
            toks = [t for t in split_re.split(m.group(1)) if t.strip()]
            keys = [tag_norm(t) for t in toks]
            # strict: ทุก token ในวงเล็บต้องอยู่ใน whitelist จึงนับ (กัน "(ก. ๗)" ฯลฯ)
            if toks and all(k in abbrev for k in keys):
                for k in keys:
                    found.add(abbrev[k]["tag"])
        for t in found:
            if hw not in seen[t]:
                seen[t].add(hw)
                index[t]["members"].append([hw, sk or ""])   # [คำแสดงผล, search_key]
    con.close()

    # ทิ้ง tag ที่ไม่มีสมาชิกเลย (ไม่ปรากฏในฉบับภูมิพโลฯ)
    index = {t: v for t, v in index.items() if v["members"]}

    # เขียนเป็นไฟล์ .js กำหนด global (server.py เสิร์ฟ .js อยู่แล้ว, ไม่ต้อง fetch json,
    # offline ได้ผ่าน sw.js) — โมดูล glossary.js/hub.js อ่านจาก window.PALI_*
    # --- null-source dict (แยกไฟล์ abbreviations-null.tsv) — สำหรับ badge anchored ---
    abbrev_null, null_syms = build_null()

    abbrev_js = json.dumps(abbrev, ensure_ascii=False, separators=(",", ":"))
    index_js = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
    abbrev_null_js = json.dumps(abbrev_null, ensure_ascii=False, separators=(",", ":"))
    null_syms_js = json.dumps(null_syms, ensure_ascii=False, separators=(",", ":"))
    js = ("/* auto-generated by build_tags.py — DO NOT EDIT. แก้ที่ abbreviations.tsv / abbreviations-null.tsv แล้วรันใหม่ */\n"
          "window.PALI_ABBREV=" + abbrev_js + ";\n"
          "window.PALI_POS_INDEX=" + index_js + ";\n"
          "window.PALI_ABBREV_NULL=" + abbrev_null_js + ";\n"
          "window.PALI_NULL_SYMS=" + null_syms_js + ";\n")
    for d in OUT_DIRS:
        with open(os.path.join(d, "tags-data.js"), "w", encoding="utf-8") as f:
            f.write(js)

    print("badge tokens:", len(abbrev), "| tags with members:", len(index))
    n_total, n_hit, n_cnt = null_stats(abbrev_null, null_syms)
    print("NULL-src: tokens=%d rows=%d badged=%d" % (len(abbrev_null), n_total, n_hit))
    print("NULL-src per-tag:", dict(n_cnt.most_common()))
    summary = {t: len(v["members"]) for t, v in sorted(
        index.items(), key=lambda kv: -len(kv[1]["members"]))}
    with open(os.path.join(HERE, "_tags_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print("wrote abbrev.json + pos_index.json to:", OUT_DIRS)


if __name__ == "__main__":
    build()
