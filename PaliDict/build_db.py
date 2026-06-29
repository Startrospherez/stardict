# -*- coding: utf-8 -*-
"""
เตรียมฐานข้อมูลสำหรับแอพ Pali Translator
- คัดลอกพจนานุกรม p2t_dict_v5.sqlite (บาลี-ไทย) จากแอพ E-Tipitaka มาไว้ในโฟลเดอร์แอพ
  (ไม่แตะต้นฉบับ)
- เพิ่มคอลัมน์ search_key (หัวศัพท์แบบ normalize) เพื่อให้ค้นแบบยืดหยุ่นได้

สำคัญ: พจนานุกรมเก็บบาลีด้วยอักขระพิเศษ Private Use Area (U+F7xx) ของฟอนต์ E-Tipitaka
ซึ่งฟอนต์ TF เรนเดอร์เป็นพยัญชนะ "ไม่มีเชิง" เพื่อให้ซ้อนพินทุได้ เช่น U+F70F = ญ
เราจึงต้องแปลง PUA เหล่านี้กลับเป็นอักษรไทยปกติตอนสร้าง search_key
มิฉะนั้นการพิมพ์ค้น เช่น "ปญฺญา" จะไม่เจอคำอย่าง ปญฺญาจกฺขุ, ปญฺญาปก ที่เก็บด้วย PUA

รันครั้งเดียว:  python build_db.py
server.py จะเรียกให้อัตโนมัติถ้ายังไม่มีไฟล์ pali_dict.sqlite
"""
import os
import re
import shutil
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DB = os.path.join(HERE, "pali_dict.sqlite")

# ตำแหน่งต้นฉบับ (โฟลเดอร์ resources ของ E-Tipitaka ที่อยู่ระดับเดียวกัน)
SOURCE_CANDIDATES = [
    os.path.join(HERE, "..", "E-Tipitaka", "resources", "p2t_dict_v5.sqlite"),
    os.path.join(HERE, "p2t_dict_v5.sqlite"),
]

# --- ตารางแปลงอักขระพิเศษ (PUA) ของฟอนต์ E-Tipitaka เป็นพยัญชนะไทยปกติ ---
# กำหนดด้วยเลข code point เพื่อความชัดเจน (ไม่ใส่อักขระพิเศษเป็นตัวอักษรในไฟล์)
#   U+F70F = ญ (โย-ญิง ไม่มีเชิง สำหรับซ้อนพินทุ)
#   U+F700/F701/F702 = ฐ (โต-ฐาน ไม่มีเชิง รูปแปรต่าง ๆ)
# หมายเหตุ: U+F71A ไม่ได้อยู่ในตารางนี้ เพราะมัน "กำกวม" ในไฟล์ต้นทาง
# (ดูฟังก์ชัน normalize) — บางที่เป็นพินทุ บางที่เป็น ฺฐ จึงต้องดูบริบท
PUA_TO_THAI = {
    chr(0xF70F): "ญ",
    chr(0xF700): "ฐ",
    chr(0xF701): "ฐ",
    chr(0xF702): "ฐ",
}

# อักขระ PUA ที่เป็น "ฐ ไม่มีเชิง" (ใช้ตรวจบริบทของ U+F71A)
PUA_THO = {chr(0xF700), chr(0xF701), chr(0xF702)}

# สระนำหน้า (เ แ โ ใ ไ U+0E40..U+0E44) ใช้ตรวจบริบทของ U+F71A
LEADING_VOWELS = {chr(c) for c in range(0x0E40, 0x0E45)}

# อักขระที่ตัดออกตอน normalize เพื่อให้ค้นแบบยืดหยุ่น
#   - อักษรไทยปกติ: พินทุ(ฺ) การันต์(์) นิคหิต(ํ)
#   - ASCII: ช่องว่าง แท็บ จุด
#   - อักขระพิเศษ (สร้างจาก code point): · ° ˚ – — ’ … zero-width / no-break space
#   - PUA เครื่องหมายประกอบ: U+F711 U+F718 U+F719 U+F71C
STRIP_CHARS = set("ฺ์ํ" + " \t.") | {
    chr(0x00B7),  # ·
    chr(0x00A0),  # no-break space
    chr(0x200B),  # zero-width space
    chr(0x00B0),  # °
    chr(0x02DA),  # ˚
    chr(0x2013),  # –
    chr(0x2014),  # —
    chr(0x2019),  # ’
    chr(0x2026),  # …
    chr(0xF711),  # PUA mark
    chr(0xF718),  # PUA mark
    chr(0xF719),  # PUA mark
    chr(0xF71C),  # PUA mark
}

_F71A = chr(0xF71A)
_THO = "ฐ"


def normalize(s: str) -> str:
    """แปลงคำเป็นรูปสำหรับค้นหา: ถอด PUA -> อักษรไทยปกติ แล้วตัดพินทุ/เครื่องหมาย

    จุดสำคัญ: U+F71A กำกวมในไฟล์ต้นทาง จึงตัดสินตามตัวถัดไป
      - ตามด้วย ฐ-PUA (F700/1/2) หรือพยัญชนะ -> เป็น "พินทุ" -> ตัดทิ้ง
        (ฐ จะมาจากตัวถัดไปเอง ไม่ให้เกิด ฐ ซ้อน เช่น สติปฏฺฐานํ)
      - ตามด้วยสระนำ (เ แ โ ใ ไ) -> เป็น "ฺฐ" -> ใส่ ฐ (เช่น กฏฺโฐ)
    สุดท้ายยุบ ฐ ที่ติดกันให้เหลือตัวเดียว (กันข้อมูลต้นทางที่เข้ารหัสซ้ำแบบอื่น)
    """
    if not s:
        return ""
    out = []
    n = len(s)
    for i, ch in enumerate(s):
        if ch == _F71A:
            nxt = s[i + 1] if i + 1 < n else ""
            if nxt in LEADING_VOWELS:
                out.append(_THO)   # ทำหน้าที่เป็น ฺฐ
            # นอกนั้นถือเป็นพินทุ -> ตัดทิ้ง
            continue
        repl = PUA_TO_THAI.get(ch)
        if repl is not None:
            out.append(repl)
        elif ch in STRIP_CHARS:
            continue
        else:
            out.append(ch)
    res = "".join(out).strip().lower()
    res = re.sub(_THO + "{2,}", _THO, res)  # ยุบ ฐ ที่ซ้อนกัน
    return res


def find_source():
    for p in SOURCE_CANDIDATES:
        if os.path.exists(p):
            return os.path.abspath(p)
    return None


def build():
    src = find_source()
    if not src:
        print("ไม่พบไฟล์ต้นฉบับ p2t_dict_v5.sqlite", file=sys.stderr)
        print("มองหาในตำแหน่ง:", file=sys.stderr)
        for p in SOURCE_CANDIDATES:
            print("  -", os.path.abspath(p), file=sys.stderr)
        sys.exit(1)

    print("คัดลอกจาก:", src)
    shutil.copyfile(src, APP_DB)

    con = sqlite3.connect(APP_DB)
    cur = con.cursor()

    cols = [r[1] for r in cur.execute("PRAGMA table_info(p2t)")]
    if "search_key" not in cols:
        cur.execute("ALTER TABLE p2t ADD COLUMN search_key TEXT")

    con.create_function("norm", 1, normalize)
    cur.execute("UPDATE p2t SET search_key = norm(headword)")

    cur.execute("CREATE INDEX IF NOT EXISTS idx_headword ON p2t(headword)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_search_key ON p2t(search_key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_roman ON p2t(roman)")

    con.commit()
    n = cur.execute("SELECT COUNT(*) FROM p2t").fetchone()[0]
    con.close()
    print(f"เสร็จสิ้น: เตรียม {n} รายการ -> {APP_DB}")


if __name__ == "__main__":
    build()
