# 新年雷雕:四字吉祥話,跟錢有關的字(錢/薪/鈔/賺)放大,其他字同大小,全部底部對齊(像「少年時代」字樣)。
# 字形直接描使用者給的原圖 素材來源/新年_原圖.png(4 行 x 4 字),每個字切開用 potrace 描成向量,再重新排版。
# 輸出 素材來源/新年_*.svg 與 default-newyear.js(5 單位 = 1mm,跟聖誕雷雕同一套)
# 需要 Pillow + numpy + potracer。用法:python _tools/build_newyear.py
import json, os
import numpy as np
from PIL import Image
import potrace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "素材來源")
IMG = os.path.join(SRC, "新年_原圖.png")
PHRASES = ["錢途無量", "薪滿意足", "鈔級好運", "躺著也賺"]   # 原圖由上到下的順序

U = 5            # 5 單位 = 1mm
BIG = 13.0       # 錢字的墨色高度(mm)
SMALL = 10.0     # 其他三字的墨色高度(mm),三個一樣高
MONEY = "錢薪鈔賺"  # 跟錢有關的字放大(BIG),其他字一律 SMALL(使用者 2026-12-22)
GAP = 0.4        # 字與字的間距(mm,以墨跡外框算)
UPS = 4          # 描圖前放大倍率,曲線比較圓順
STAGGER = "bottom"  # 小字位置:bottom = 全部底部對齊(使用者 2026-12-22 指定像「少年時代」那樣排);zigzag = 一低一高

def runs(v):
    out, s = [], None
    for i, x in enumerate(v):
        if x and s is None: s = i
        if not x and s is not None: out.append((s, i)); s = None
    if s is not None: out.append((s, len(v)))
    return out

def split_chars(b):
    """每行用最大的 3 個空隙切成 4 個字(滿 這種左右分開的字才不會被切斷),回傳 [(boxes, 行高px)]"""
    rows = [r for r in runs(b.sum(1) > 0) if r[1] - r[0] > 20]
    assert len(rows) == 4, rows
    out = []
    for y0, y1 in rows:
        cols = runs(b[y0:y1].sum(0) > 0)
        cuts = sorted(sorted(range(len(cols) - 1), key=lambda i: cols[i+1][0] - cols[i][1], reverse=True)[:3])
        groups, start = [], 0
        for c in cuts + [len(cols) - 1]:
            groups.append((cols[start][0], cols[c][1])); start = c + 1
        boxes = []
        for x0, x1 in groups:
            ys = np.where(b[y0:y1, x0:x1].any(1))[0]
            boxes.append((x0, y0 + ys[0], x1, y0 + ys[-1] + 1))
        out.append((boxes, y1 - y0))
    return out

def trace(gray, box):
    """把一個字描成輪廓 [(cmd, pts)],座標是原圖 px、以字框左上角為原點"""
    x0, y0, x1, y1 = box
    pad = 4
    crop = Image.fromarray(gray[y0-pad:y1+pad, x0-pad:x1+pad])
    crop = crop.resize((crop.width*UPS, crop.height*UPS), Image.LANCZOS)
    path = potrace.Bitmap(np.array(crop) >= 128).trace(turdsize=20, alphamax=1.0, opticurve=True, opttolerance=0.2)   # potracer 把 True 當白底
    f = lambda p: ((p.x if hasattr(p, "x") else p[0]) / UPS - pad, (p.y if hasattr(p, "y") else p[1]) / UPS - pad)
    curves = []
    for c in path:
        segs = [("M", [f(c.start_point)])]
        for s in c.segments:
            if s.is_corner: segs.append(("L", [f(s.c), f(s.end_point)]))
            else: segs.append(("C", [f(s.c1), f(s.c2), f(s.end_point)]))
        curves.append(segs)
    return curves

def build(phrase, char_curves, boxes, rowH_px):
    sizes = [BIG if ch in MONEY else SMALL for ch in phrase]
    # 每個字照「墨色高度」縮放,同一級的字看起來才一樣大(使用者 2026-12-22:其他三字要一樣大)
    scales = [sz * U / (b[3]-b[1]) for sz, b in zip(sizes, boxes)]   # 原圖 px → SVG 單位
    hs = [(b[3]-b[1]) * s for b, s in zip(boxes, scales)]
    ws = [(b[2]-b[0]) * s for b, s in zip(boxes, scales)]
    lineH = max(hs)
    pad = 0.5 * U
    x = pad; d = []
    for i in range(4):
        if STAGGER == "bottom":              dy = lineH - hs[i]       # 底部對齊同一條線
        elif sizes[i] == BIG:                dy = (lineH - hs[i]) / 2
        elif STAGGER == "zigzag" and i == 1: dy = lineH - hs[i]   # 第一個小字靠下
        elif STAGGER == "zigzag":            dy = 0                # 第二個小字靠上
        else:                                dy = lineH - hs[i]
        ox, oy, s = x, pad + dy, scales[i]
        for segs in char_curves[i]:
            for cmd, pts in segs:
                d.append(cmd + " " + " ".join("%.2f %.2f" % (ox + px*s, oy + py*s) for px, py in pts))
            d.append("Z")
        x += ws[i] + GAP * U
    W, H = x - GAP*U + pad, lineH + 2*pad
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%.2fmm" height="%.2fmm" viewBox="0 0 %.2f %.2f">'
           '<path d="%s" fill="#231815" fill-rule="evenodd"/></svg>') % (W/U, H/U, W, H, " ".join(d))
    return svg, W, H

if __name__ == "__main__":
    gray = np.array(Image.open(IMG).convert("L"))
    designs = {}
    for ph, (boxes, rowH) in zip(PHRASES, split_chars(gray < 128)):
        svg, W, H = build(ph, [trace(gray, b) for b in boxes], boxes, rowH)
        designs[ph] = svg
        with open(os.path.join(SRC, "新年_%s.svg" % ph), "w", encoding="utf-8") as fp: fp.write(svg)
        print(ph, "%.1f x %.1f mm" % (W/U, H/U))
    with open(os.path.join(ROOT, "default-newyear.js"), "w", encoding="utf-8") as fp:
        fp.write("// 新年雷雕:四字吉祥話,錢字放大、底部對齊(描自 素材來源/新年_原圖.png,已轉向量),原稿在 素材來源/新年_*.svg,重產用 _tools/build_newyear.py\n")
        fp.write("const NEWYEAR_DESIGNS = " + json.dumps(designs, ensure_ascii=False, indent=0) + ";\n")
