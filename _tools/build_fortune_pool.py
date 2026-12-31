"""把新年村籤文原稿 (lucky-cat-catch/fortune/籤文.txt) 轉成 default-fortune.js，給「客製喵神籤小卡」隨機抽宜忌／財運人際健康用。
python _tools/build_fortune_pool.py   （籤文改了要重跑）"""
import json, re, os
SRC = r'D:\Niyan\WEB\lucky-cat-catch\fortune\籤文.txt'
CATS = {'財運': 'wealth', '人際': 'social', '健康': 'health'}
LV = {'小吉': 1, '吉': 2, '中吉': 3, '大吉': 4, '超吉': 5}
pool = {'yi': [], 'ji': [], 'say': [], 'result': {}}
sec = None
for line in open(SRC, encoding='utf-8-sig'):
    line = line.strip()
    if not line or line.startswith('#'): continue
    m = re.match(r'^\[(.+)\]$', line)
    if m:
        p = m.group(1).split()
        if p[0] in ('宜', '忌', '喵神曰'): sec = {'宜': 'yi', '忌': 'ji', '喵神曰': 'say'}[p[0]]
        elif p[0] in CATS and len(p) > 1 and p[1] in LV: sec = (CATS[p[0]], LV[p[1]])
        else: sec = None   # 情境句不用（遊戲 12/28 起也不接情境）
        continue
    if sec is None: continue
    if isinstance(sec, tuple): pool['result'].setdefault(sec[0], {}).setdefault(str(sec[1]), []).append(line)
    else: pool[sec].append(line)
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'default-fortune.js')
open(out, 'w', encoding='utf-8', newline='\n').write('/* 自動產生：_tools/build_fortune_pool.py ← 新年村 fortune/籤文.txt */\nwindow.FORTUNE_POOL = ' + json.dumps(pool, ensure_ascii=False) + ';\n')
print(out, {k: len(v) for k, v in pool.items() if k != 'result'}, {c: {l: len(x) for l, x in d.items()} for c, d in pool['result'].items()})
