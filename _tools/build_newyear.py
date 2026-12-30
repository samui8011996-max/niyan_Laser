# 新年雷雕 v2(使用者 2026-12-30 改新版):五款「小圖示＋吉祥話」— 羊羊得億／鈔級好運／錢途無量／躺著也賺／薪滿意足。
# 原稿是使用者的 D:/Niyan/新年雷雕.ai(工作區域 2~6),以 600dpi 轉成 素材來源/新年_原圖/<吉祥話>.png,這支把它描成向量。
# 五款用同一個縮放比例(線條粗細一致),最寬那款 = MAX_W mm。
# 輸出 素材來源/新年_*.svg 與 default-newyear.js(5 單位 = 1mm,跟聖誕雷雕同一套)。舊的四字版留在使用者本機,不在 repo。
# 需要 Pillow + numpy + potracer。用法:python _tools/build_newyear.py
import json, os
import numpy as np
from PIL import Image
import potrace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "素材來源")
PHRASES = ["羊羊得億", "鈔級好運", "錢途無量", "躺著也賺", "薪滿意足"]
DPI = 600        # 原圖解析度
MAX_W = 34.0     # 最寬那款的墨色寬度(mm);其他款同比例。木片約 7cm、貓坐中間,圖要放在貓前面那塊(約中心往前 8~33mm)
U = 5            # 5 單位 = 1mm
PAD = 0.5        # 四周留白(mm)

def ink_box(a):
    ys = np.where(a.any(1))[0]; xs = np.where(a.any(0))[0]
    return xs[0], ys[0], xs[-1] + 1, ys[-1] + 1

if __name__ == "__main__":
    imgs = {p: np.array(Image.open(os.path.join(SRC, "新年_原圖", p + ".png")).convert("L")) < 128 for p in PHRASES}
    boxes = {p: ink_box(a) for p, a in imgs.items()}
    widest = max(b[2] - b[0] for b in boxes.values())
    k = MAX_W * U / widest        # 原圖 px → SVG 單位(五款同比例)
    designs = {}
    for p in PHRASES:
        x0, y0, x1, y1 = boxes[p]; a = imgs[p][y0:y1, x0:x1]
        path = potrace.Bitmap(~a).trace(turdsize=40, alphamax=1.0, opticurve=True, opttolerance=0.2)   # potracer 把 True 當白底
        f = lambda q: "%.2f %.2f" % (PAD * U + (q.x if hasattr(q, "x") else q[0]) * k, PAD * U + (q.y if hasattr(q, "y") else q[1]) * k)
        d = []
        for c in path:
            d.append("M " + f(c.start_point))
            for s in c.segments:
                d.append(("L %s L %s" % (f(s.c), f(s.end_point))) if s.is_corner else ("C %s %s %s" % (f(s.c1), f(s.c2), f(s.end_point))))
            d.append("Z")
        W, H = (x1 - x0) * k + 2 * PAD * U, (y1 - y0) * k + 2 * PAD * U
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%.2fmm" height="%.2fmm" viewBox="0 0 %.2f %.2f">'
               '<path d="%s" fill="#231815" fill-rule="evenodd"/></svg>') % (W / U, H / U, W, H, " ".join(d))
        designs[p] = svg
        with open(os.path.join(SRC, "新年_%s.svg" % p), "w", encoding="utf-8") as fp: fp.write(svg)
        print(p, "%.1f x %.1f mm" % (W / U, H / U))
    with open(os.path.join(ROOT, "default-newyear.js"), "w", encoding="utf-8") as fp:
        fp.write("// 新年雷雕 v2(2026-12-30):五款小圖示＋吉祥話,描自使用者 新年雷雕.ai(素材來源/新年_原圖/*.png),原稿在 素材來源/新年_*.svg,重產用 _tools/build_newyear.py\n")
        fp.write("const NEWYEAR_DESIGNS = " + json.dumps(designs, ensure_ascii=False, indent=0) + ";\n")
