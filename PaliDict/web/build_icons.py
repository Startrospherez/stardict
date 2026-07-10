"""
Generate icon-512-maskable.png from root icon.png.

icon.png (2026x2040) has "พจนานุกรม / PALI" text baked near the bottom edge,
plus a thin white rounded-corner border baked near the very top edge.
Android applies its own adaptive-icon mask (circle/squircle/etc) to maskable
icons, keeping only the center ~66-80% "safe zone" — anything near an edge
(the text band, or the source's own border) gets clipped on the home screen.

Fix: crop a square of just the glyph (leaf+star+พ, skipping the text band
below and the white border strip above), then paste it at ~69% scale onto a
flat gold canvas (sampled from the icon's own background) so there's a
generous solid-color margin on all 4 sides — safe under any mask shape.

icon-192.png / icon-512.png / favicon-32.png are unaffected (purpose="any",
never masked) — this script does not touch them.

Run after replacing icon.png: `python PaliDict/web/build_icons.py`
Writes to both PaliDict/web/ and PaliDict/ (kept in sync per project rule).
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "icon.png"
OUT_DIRS = [ROOT / "PaliDict" / "web", ROOT / "PaliDict"]

TOP_MARGIN = 90      # px to skip below the top edge (avoids baked-in white border)
BOTTOM_FRACTION = 0.72  # crop ends here (avoids the "พจนานุกรม / PALI" text band but keeps full leaf)
# Android's adaptive-icon safe zone is a centered circle only ~61% of the full
# icon diameter (66dp out of 108dp) — content outside that risks getting clipped
# by some launcher mask shapes. 352/512 (~69%) was still too tight; drop to ~290.
INNER_SIZE = 290      # glyph size within the 512x512 canvas (~57% — safe margin all sides)
BG = (224, 182, 108, 255)  # gold sampled from icon.png's own background

def main():
    im = Image.open(SRC).convert("RGBA")
    w, h = im.size
    y0, y1 = TOP_MARGIN, int(h * BOTTOM_FRACTION)
    side = y1 - y0
    x0 = (w - side) // 2
    crop = im.crop((x0, y0, x0 + side, y1)).resize((INNER_SIZE, INNER_SIZE), Image.LANCZOS)
    canvas_margin = (512 - INNER_SIZE) // 2
    for d in OUT_DIRS:
        canvas = Image.new("RGBA", (512, 512), BG)
        canvas.paste(crop, (canvas_margin, canvas_margin), crop)
        canvas.save(d / "icon-512-maskable.png")
    print("wrote icon-512-maskable.png to", [str(d) for d in OUT_DIRS])

if __name__ == "__main__":
    main()
