# -*- coding: utf-8 -*-
"""
สร้าง/อัปเดตไฟล์ฐานข้อมูลสำหรับเว็บ (dict.sqlite.gz) จาก ../pali_dict.sqlite
และคัดลอกฟอนต์มาไว้ในโฟลเดอร์ web

ใช้เมื่อฐานข้อมูลต้นทางเปลี่ยน:
    python build_web_assets.py

ขั้นตอน:
  1) คัดลอก ../pali_dict.sqlite (ที่ build_db.py สร้างไว้ พร้อมคอลัมน์ search_key)
  2) ลบ index ที่เว็บไม่ใช้ (เหลือ idx_search_key) แล้ว VACUUM ลดขนาด
  3) บีบอัดเป็น dict.sqlite.gz (คลายในเบราว์เซอร์ด้วย DecompressionStream)
"""
import gzip
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "pali_dict.sqlite")
TMP = os.path.join(HERE, "_dict_tmp.sqlite")
OUT_GZ = os.path.join(HERE, "dict.sqlite.gz")
FONT_SRC = os.path.join(HERE, "..", "pali-font.ttf")
FONT_DST = os.path.join(HERE, "pali-font.ttf")


def main():
    if not os.path.exists(SRC):
        raise SystemExit(f"ไม่พบ {SRC} — รัน ../build_db.py ก่อน")

    shutil.copyfile(SRC, TMP)
    con = sqlite3.connect(TMP)
    for idx in ("idx_headword", "idx_roman"):
        con.execute(f"DROP INDEX IF EXISTS {idx}")
    con.execute("VACUUM")
    con.close()

    with open(TMP, "rb") as f:
        data = f.read()
    with gzip.open(OUT_GZ, "wb", compresslevel=9) as g:
        g.write(data)
    os.remove(TMP)

    if os.path.exists(FONT_SRC):
        shutil.copyfile(FONT_SRC, FONT_DST)

    mb = os.path.getsize(OUT_GZ) / 1048576
    print(f"เสร็จสิ้น: {OUT_GZ} ({mb:.2f} MB)")


if __name__ == "__main__":
    main()
