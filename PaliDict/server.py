# -*- coding: utf-8 -*-
"""
Pali Translator - เซิร์ฟเวอร์ค้นพจนานุกรมบาลี-ไทย (ใช้ส่วนตัว)
ใช้เฉพาะไลบรารีมาตรฐานของ Python ไม่ต้องติดตั้งอะไรเพิ่ม

รัน:  python server.py
แล้วเปิดเบราว์เซอร์ที่ http://127.0.0.1:8765
(ไฟล์ เปิดพจนานุกรม.bat จะทำให้อัตโนมัติ)
"""
import json
import os
import sqlite3
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import build_db
# ใช้ normalize ตัวเดียวกับตอนสร้าง search_key (ถอด PUA + ตัดพินทุ/เครื่องหมาย)
# เพื่อให้คำที่ผู้ใช้พิมพ์ค้น ตรงกับ search_key ในฐานข้อมูลเสมอ
from build_db import normalize

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "pali_dict.sqlite")
INDEX_HTML = os.path.join(HERE, "index.html")
FONT_PATH = os.path.join(HERE, "pali-font.ttf")
BIND_HOST = "0.0.0.0"
BROWSER_HOST = "127.0.0.1"
PORT = 8765
PORT_RANGE = 10  # ถ้าพอร์ตไม่ว่าง จะลองพอร์ตถัดไปได้ถึง 8765..8774


def ensure_db():
    if not os.path.exists(DB_PATH):
        print("ยังไม่มีฐานข้อมูล กำลังเตรียม...")
        build_db.build()


def get_conn():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


# เปิด connection แบบใช้ร่วม (read-only pattern, query สั้น ๆ ปลอดภัยพอสำหรับ local)
_conn = None
_lock = threading.Lock()


def query_db(sql, params=()):
    global _conn
    with _lock:
        if _conn is None:
            _conn = get_conn()
        return _conn.execute(sql, params).fetchall()


def clean_headword(hw):
    """ลบ no-break space (U+00A0) และ zero-width space (U+200B) ที่ปนมาในหัวศัพท์
    ของไฟล์ต้นทาง ทำให้หัวศัพท์อย่าง 'ปฏฺฐ าน' กลายเป็น 'ปฏฺฐาน' ไม่มีช่องว่างแปลก ๆ
    (ไม่แตะช่องว่างปกติ U+0020 ที่อาจคั่นหลายคำ เช่น 'ปิฏฺิ และ ปิฏฺี')"""
    if not hw:
        return hw
    return hw.replace(chr(0x00A0), "").replace(chr(0x200B), "")


def row_to_dict(r):
    return {
        "id": r["_id"],
        "headword": clean_headword(r["headword"]),
        "content": r["content"],
        "roman": r["roman"],
        "eng": r["eng_content"],
        "source": r["source"],
        "read": r["read"] if "read" in r.keys() else None,
        "type": r["type"] if "type" in r.keys() else None,
    }


def search(q, limit=60):
    q = (q or "").strip()
    if not q:
        return []
    nk = normalize(q)
    is_latin = all(ord(c) < 128 for c in nk if c.strip())

    results = []
    seen = set()

    def add(rows, tier):
        for r in rows:
            if r["_id"] in seen:
                continue
            seen.add(r["_id"])
            d = row_to_dict(r)
            d["_tier"] = tier
            results.append(d)

    base = "SELECT _id, headword, content, roman, eng_content, source, read, type FROM p2t WHERE "

    if is_latin and nk:
        # ค้นจากคำอ่านโรมัน
        add(query_db(base + "lower(roman)=? LIMIT ?", (nk, limit)), 0)
        add(query_db(base + "lower(roman) LIKE ? ORDER BY length(roman) LIMIT ?", (nk + "%", limit)), 1)
        add(query_db(base + "lower(roman) LIKE ? ORDER BY length(roman) LIMIT ?", ("%" + nk + "%", limit)), 2)
    else:
        # ค้นจากหัวศัพท์บาลีอักษรไทย (ทั้งแบบตรงตัวและแบบ normalize)
        add(query_db(base + "headword=? LIMIT ?", (q, limit)), 0)
        add(query_db(base + "search_key=? LIMIT ?", (nk, limit)), 0)
        add(query_db(base + "headword LIKE ? ORDER BY length(headword) LIMIT ?", (q + "%", limit)), 1)
        add(query_db(base + "search_key LIKE ? ORDER BY length(search_key) LIMIT ?", (nk + "%", limit)), 1)
        add(query_db(base + "search_key LIKE ? ORDER BY length(search_key) LIMIT ?", ("%" + nk + "%", limit)), 2)

    results.sort(key=lambda d: (d["_tier"], len(d["headword"] or "")))
    return results[:limit]


PAGE_FALLBACK = "<h1>ไม่พบ index.html</h1>"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # เงียบ ไม่รก console

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            if os.path.exists(INDEX_HTML):
                with open(INDEX_HTML, "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            else:
                self._send(200, PAGE_FALLBACK, "text/html; charset=utf-8")
            return

        # เสิร์ฟไฟล์โมดูล .js/.css (เช่น notebook.js, pos-badge.css)
        # ใช้ basename กัน path traversal และเสิร์ฟเฉพาะไฟล์ที่มีอยู่จริงใน HERE
        if path.endswith(".js") or path.endswith(".css"):
            fp = os.path.join(HERE, os.path.basename(path))
            if os.path.exists(fp):
                ctype = "text/javascript; charset=utf-8" if path.endswith(".js") else "text/css; charset=utf-8"
                with open(fp, "rb") as f:
                    self._send(200, f.read(), ctype)
            else:
                self._send(404, b"not found", "text/plain")
            return

        # เสิร์ฟ icon/favicon (.png) — basename กัน path traversal
        if path.endswith(".png"):
            fp = os.path.join(HERE, os.path.basename(path))
            if os.path.exists(fp):
                with open(fp, "rb") as f:
                    self._send(200, f.read(), "image/png")
            else:
                self._send(404, b"not found", "text/plain")
            return

        if path == "/pali-font.ttf":
            if os.path.exists(FONT_PATH):
                with open(FONT_PATH, "rb") as f:
                    self._send(200, f.read(), "font/ttf")
            else:
                self._send(404, b"font not found", "text/plain")
            return

        if path in ("/LICENSE", "/NOTICE"):
            fp = os.path.join(HERE, path.lstrip("/"))
            if os.path.exists(fp):
                with open(fp, "rb") as f:
                    self._send(200, f.read(), "text/plain; charset=utf-8")
            else:
                self._send(404, b"not found", "text/plain")
            return

        if path == "/api/search":
            qs = parse_qs(parsed.query)
            q = qs.get("q", [""])[0]
            try:
                res = search(q)
                self._send(200, json.dumps({"ok": True, "count": len(res), "results": res}, ensure_ascii=False))
            except Exception as e:
                self._send(500, json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
            return

        if path == "/api/srccounts":
            try:
                named = query_db("SELECT COUNT(*) c FROM p2t WHERE source IS NOT NULL")[0]["c"]
                bhumi = query_db("SELECT COUNT(*) c FROM p2t WHERE source LIKE '%ภูมิพโลภิกขุ%'")[0]["c"]
                unknown = query_db("SELECT COUNT(*) c FROM p2t WHERE source IS NULL")[0]["c"]
                self._send(200, json.dumps({
                    "ok": True, "named": named, "bhumi": bhumi, "pathan": named - bhumi, "unknown": unknown
                }, ensure_ascii=False))
            except Exception as e:
                self._send(500, json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
            return

        if path == "/api/random":
            try:
                rows = query_db(
                    "SELECT _id, headword, content, roman, eng_content, source, read, type "
                    "FROM p2t WHERE content!='' ORDER BY RANDOM() LIMIT 1"
                )
                d = row_to_dict(rows[0]) if rows else None
                self._send(200, json.dumps({"ok": True, "result": d}, ensure_ascii=False))
            except Exception as e:
                self._send(500, json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
            return

        self._send(404, json.dumps({"ok": False, "error": "not found"}, ensure_ascii=False))


class DictServer(ThreadingHTTPServer):
    # ปิด SO_REUSEADDR: บน Windows ค่า default ของ HTTPServer (=1) ทำให้ bind
    # พอร์ตซ้ำได้โดยไม่ error ส่งผลให้มีหลายเซิร์ฟเวอร์แย่งพอร์ตเดียวกัน
    # เมื่อปิดไว้ การ bind ซ้ำจะเกิด OSError และเข้าสู่ logic ตรวจจับด้านล่าง
    allow_reuse_address = False
    daemon_threads = True


def is_our_server(port):
    """เช็คว่าพอร์ตนี้คือเซิร์ฟเวอร์ Pali Translator ของเราที่รันอยู่แล้วหรือไม่"""
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://{BROWSER_HOST}:{port}/api/search?q=__ping__", timeout=2) as r:
            data = json.loads(r.read().decode("utf-8"))
            return bool(data.get("ok"))
    except Exception:
        return False


def open_browser_later(url):
    if "--no-browser" not in sys.argv:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()


def main():
    ensure_db()
    # อุ่นเครื่อง connection
    query_db("SELECT 1")

    # ลองจองพอร์ต ถ้าไม่ว่างให้ขยับไปพอร์ตถัดไป
    server = None
    chosen_port = None
    for port in range(PORT, PORT + PORT_RANGE):
        try:
            server = DictServer((BIND_HOST, port), Handler)
            chosen_port = port
            break
        except OSError:
            # พอร์ตไม่ว่าง — ถ้าเป็นเซิร์ฟเวอร์ของเราเองที่รันค้างอยู่ ก็แค่เปิดเบราว์เซอร์ไปหามัน
            if port == PORT and is_our_server(port):
                url = f"http://{BROWSER_HOST}:{port}/"
                print(f"พจนานุกรมเปิดอยู่แล้วที่ {url} — กำลังเปิดเบราว์เซอร์ให้")
                open_browser_later(url)
                return
            continue

    if server is None:
        print("เปิดเซิร์ฟเวอร์ไม่ได้: พอร์ต 8765-8774 ไม่ว่างทั้งหมด", file=sys.stderr)
        print("ลองปิดโปรแกรมที่ใช้พอร์ตเหล่านี้ แล้วเปิดใหม่อีกครั้ง", file=sys.stderr)
        sys.exit(1)

    url = f"http://{BROWSER_HOST}:{chosen_port}/"
    print(f"Pali Translator พร้อมใช้งานที่ {url}")
    if chosen_port != PORT:
        print(f"(พอร์ต {PORT} ไม่ว่าง จึงใช้ {chosen_port} แทน)")
    print("ปิดเซิร์ฟเวอร์ด้วย Ctrl+C หรือปิดหน้าต่างนี้")

    open_browser_later(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nปิดเซิร์ฟเวอร์แล้ว")
        server.shutdown()


if __name__ == "__main__":
    main()
