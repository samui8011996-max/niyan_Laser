# 新年雷雕:四字吉祥話,大小大小交錯排版,jf 粉圓加粗後轉外框。
# 輸出 素材來源/新年_*.svg 與 default-newyear.js(5 單位 = 1mm,跟聖誕雷雕同一套)
# 需要 fontTools + skia-python。用法:python _tools/build_newyear.py [--png 預覽資料夾]
import json, os, sys
import skia
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "素材來源")
FONT = os.path.join(SRC, "jf-openhuninn-2.0.ttf")
PHRASES = ["錢途無量", "薪滿意足", "鈔級好運", "躺著也賺"]

U = 5            # 5 單位 = 1mm
BIG = 13.0       # 大字字身(mm)
SMALL = 9.0      # 小字字身(mm)
GAP = 0.9        # 字與字的間距(mm,以墨跡外框算)
BOLD = 0         # 加粗:描邊寬度佔字身比例。粉圓原字重就夠粗,加粗會把 無/意/足/賺 的小內框塞死,所以 0
STAGGER = "zigzag"  # 小字位置:zigzag = 第一個小字靠下、第二個靠上

class SkiaPen(BasePen):
    def __init__(self, gs, path):
        super().__init__(gs); self.p = path
    def _moveTo(self, pt): self.p.moveTo(*pt)
    def _lineTo(self, pt): self.p.lineTo(*pt)
    def _curveToOne(self, a, b, c): self.p.cubicTo(*a, *b, *c)
    def _qCurveToOne(self, a, b): self.p.quadTo(*a, *b)
    def _closePath(self): self.p.close()

font = TTFont(FONT)
gs = font.getGlyphSet(); cmap = font.getBestCmap(); upm = font["head"].unitsPerEm

def glyph_path(ch, size_mm):
    """回傳已加粗、已合併、y 軸朝下、單位=SVG 單位 的 skia.Path"""
    p = skia.Path()
    gs[cmap[ord(ch)]].draw(SkiaPen(gs, p))
    s = size_mm * U / upm
    p.transform(skia.Matrix.Scale(s, -s))
    if not BOLD:
        return skia.Op(p, skia.Path(), skia.PathOp.kUnion_PathOp)
    stroke = skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=size_mm*U*BOLD,
                        StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap)
    outline = skia.Path()
    stroke.getFillPath(p, outline)
    return skia.Op(skia.Op(p, outline, skia.PathOp.kUnion_PathOp), skia.Path(), skia.PathOp.kUnion_PathOp)

def build(phrase):
    sizes = [BIG, SMALL, BIG, SMALL]
    paths = [glyph_path(c, s) for c, s in zip(phrase, sizes)]
    bounds = [p.computeTightBounds() for p in paths]
    # 大字墨跡高度當整列高度
    rowH = max(bounds[i].height() for i in (0, 2))
    x = 0; out = skia.Path()
    for i, (p, b) in enumerate(zip(paths, bounds)):
        if sizes[i] == BIG:
            dy = (rowH - b.height())/2 - b.top()          # 大字垂直置中
        elif STAGGER == "zigzag" and i == 1:
            dy = rowH - b.height() - b.top()              # 第一個小字靠下
        elif STAGGER == "zigzag":
            dy = -b.top()                                  # 第二個小字靠上
        else:
            dy = rowH - b.height() - b.top()              # 全部貼底
        q = skia.Path(p); q.offset(x - b.left(), dy)
        out.addPath(q)
        x += b.width() + GAP*U
    out = skia.Op(out, skia.Path(), skia.PathOp.kUnion_PathOp)
    b = out.computeTightBounds()
    pad = 0.5*U
    out.offset(pad - b.left(), pad - b.top())
    W, H = b.width() + 2*pad, b.height() + 2*pad
    svgd = path_to_d(out)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%.2fmm" height="%.2fmm" viewBox="0 0 %.2f %.2f">'
           '<path d="%s" fill="#231815" fill-rule="nonzero"/></svg>') % (W/U, H/U, W, H, svgd)
    return svg, out, W, H

def path_to_d(path):
    it = skia.Path.Iter(path, False); out = []
    f = lambda pts: " ".join("%.2f %.2f" % (p.x(), p.y()) for p in pts)
    while True:
        verb, pts = it.next()
        if verb == skia.Path.Verb.kDone_Verb: break
        if verb == skia.Path.Verb.kMove_Verb: out.append("M " + f(pts[:1]))
        elif verb == skia.Path.Verb.kLine_Verb: out.append("L " + f(pts[1:]))
        elif verb == skia.Path.Verb.kQuad_Verb: out.append("Q " + f(pts[1:]))
        elif verb == skia.Path.Verb.kCubic_Verb: out.append("C " + f(pts[1:]))
        elif verb == skia.Path.Verb.kConic_Verb:
            # 圓角描邊會產生 conic,轉成二次曲線
            quads = skia.Path.ConvertConicToQuads(pts[0], pts[1], pts[2], it.conicWeight(), 2)
            for k in range(1, len(quads), 2): out.append("Q " + f(quads[k:k+2]))
        elif verb == skia.Path.Verb.kClose_Verb: out.append("Z")
    return " ".join(out)

if __name__ == "__main__":
    png_dir = sys.argv[sys.argv.index("--png")+1] if "--png" in sys.argv else None
    designs = {}
    for ph in PHRASES:
        svg, path, W, H = build(ph)
        designs[ph] = svg
        with open(os.path.join(SRC, "新年_%s.svg" % ph), "w", encoding="utf-8") as fp: fp.write(svg)
        print(ph, "%.1f x %.1f mm" % (W/U, H/U))
        if png_dir:
            sc = 6
            surf = skia.Surface(int(W*sc/U*5), int(H*sc/U*5))
            c = surf.getCanvas(); c.clear(skia.ColorWHITE); c.scale(sc, sc)
            c.drawPath(path, skia.Paint(Color=skia.ColorBLACK, AntiAlias=True))
            surf.makeImageSnapshot().save(os.path.join(png_dir, "新年_%s.png" % ph))
    with open(os.path.join(ROOT, "default-newyear.js"), "w", encoding="utf-8") as fp:
        fp.write("// 新年雷雕:四字吉祥話,大小大小交錯(jf 粉圓加粗,已轉外框),原稿在 素材來源/新年_*.svg,重產用 _tools/build_newyear.py\n")
        fp.write("const NEWYEAR_DESIGNS = " + json.dumps(designs, ensure_ascii=False, indent=0) + ";\n")
