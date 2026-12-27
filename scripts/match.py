"""Find the stock font closest to the lettering in a screenshot: render the same words in every font and compare shapes."""
import os, glob, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import look
HT = 72

def comps(m):
    """connected parts of a mask -> list of (area, x0, y0, x1, y1, runs)"""
    P = []; f = lambda i: i if P[i] == i else f(P[i]); prev = []; R = []
    for y, row in enumerate(m):
        d = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(np.int8), [0])))); cur = []
        for a, b in zip(d[::2], d[1::2]):
            i = len(P); P.append(i); R.append((y, a, b)); cur.append((a, b, i))
            for c, e, j in prev:
                if c < b and a < e: P[f(j)] = f(i)
        prev = cur
    G = {}
    for i, r in enumerate(R):
        k = i
        while P[k] != k: k = P[k]
        G.setdefault(k, []).append(r)
    return [(sum(b - a for _, a, b in g), min(r[1] for r in g), g[0][0], max(r[2] for r in g), max(r[0] for r in g) + 1, g) for g in G.values()]
def clean(m):
    """keep the line of letters: drop what touches the border, specks, and blobs off the line; None when nothing text-like is left"""
    h, w = m.shape; C = [c for c in comps(m) if c[1] > 0 and c[2] > 0 and c[3] < w and c[4] < h and c[0] >= 6]
    if not C: return None
    C.sort(key=lambda c: c[4] - c[2]); t = sum(c[0] for c in C) / 2; H0 = 1
    for c in C:
        t -= c[0]; H0 = c[4] - c[2]
        if t <= 0: break
    C = [c for c in C if c[4] - c[2] <= 2.4 * H0 and c[0] >= .012 * H0 * H0]; M = [c for c in C if c[4] - c[2] >= .6 * H0]
    if not M: return None
    mid = np.median([(c[2] + c[4]) / 2 for c in M])
    C = sorted((c for c in C if abs((c[2] + c[4]) / 2 - mid) < 1.6 * H0), key=lambda c: c[1]); G = [[]]; e = None
    for c in C:
        if e is not None and c[1] - e > .9 * H0: G.append([])
        G[-1].append(c); e = max(c[3], e or 0) if G[-1][:-1] else c[3]
    o = np.zeros_like(m)
    for c in max(G, key=lambda g: sum(c[0] for c in g)):
        for y, a, b in c[5]: o[y, a:b] = 1
    return o
def holes(m):
    """letters printed on a coloured box show up as holes in it"""
    h, w = m.shape
    for c in comps(m):
        if (c[3] - c[1]) * (c[4] - c[2]) > .12 * h * w and c[0] > .4 * (c[3] - c[1]) * (c[4] - c[2]):
            o = np.ones((c[4] - c[2], c[3] - c[1]), np.uint8)
            for y, a, b in c[5]: o[y - c[2], a - c[1]:b - c[1]] = 0
            yield o, c[2], c[1]
def norm(m):
    y = np.flatnonzero(m.any(1)); x = np.flatnonzero(m.any(0))
    if len(y) < 6 or len(x) < 6: return None
    m = m[y[0]:y[-1] + 1, x[0]:x[-1] + 1]; return m, m.shape[1] / m.shape[0]
def fit(m, W): return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, HT), Image.BOX).filter(ImageFilter.GaussianBlur(1.3)), np.float32) / 255
def masks(im):
    """the letters may be any flat colour on any background: try each main colour, and the inverse of the background"""
    s = min(1, 900 / im.width, 260 / im.height); s = max(s, 160 / im.height) if im.height < 160 else s
    im = im.resize((max(8, round(im.width * s)), max(8, round(im.height * s))), Image.LANCZOS); out = []
    for n in (2, 3, 5, 8):
        q = np.asarray(im.quantize(n, method=Image.Quantize.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE))
        for k in range(n): out.append(q == k)
        edge = np.concatenate((q[0], q[-1], q[:, 0], q[:, -1])); out.append(q != np.bincount(edge).argmax())
    px = np.asarray(im, np.float32); g = np.asarray(im.convert("L"), np.float32); out += [g > 225, g < 40]; res = []
    for m in out:
        for u, y, x in ([(m.astype(np.uint8), 0, 0)] if .01 < m.mean() < .8 else []) + (list(holes(m.astype(np.uint8))) if m.mean() > .08 else []):
            c = clean(u); r = norm(c) if c is not None else None
            if r and r[0].mean() > .08:
                v = float(px[y:y + c.shape[0], x:x + c.shape[1]][c > 0].std(0).max()); res.append((*r, math.exp(-max(0, v - 30) / 90)))     # letters are one colour; fill + outline together is not
    return res
def render(F, text, wk, burn):
    """the words in every font, drawn by the same renderer as the video (Thai marks land where they really do)"""
    P = [look.meta(p) for _, _, p in F]; q = 90; W = int(max(m["f"].getlength(text) for m in P) / 1000 * q) + 120; rh = 260; H = rh * len(F); H += H % 2; W += W % 2
    Image.new("RGB", (W, H), "#000").save(f"{wk}/ref_bg.png"); A = look.Ass(W, H, {"preset": "clean"}, wk)
    for i, ((_, _, p), m) in enumerate(zip(F, P)):
        A.used[p] = m; A.ev.append(f"Dialogue: 0,0:00:00.00,0:00:09.00,D,,0,0,0,,{{\\an4\\fn{m['full']}\\fs{q * (m['asc'] + m['desc']):.1f}\\pos(50,{i * rh + rh / 2:.0f})\\1c&HFFFFFF&}}{text}")
    im = np.asarray(burn(A, "ref_bg.png", "ref").convert("L")) > 127
    return [norm(im[i * rh:(i + 1) * rh].astype(np.uint8)) for i in range(len(F))]
def files(wk):
    for p in sorted(glob.glob(os.path.join(look.FD, "*_*.ttf"))):
        k, w = os.path.basename(p)[:-4].rsplit("_", 1)
        if k in look.FONTS: yield k, w, p
def match(img, text, wk, burn, box=None, top=6):
    """-> [(score, font, weight, picture)] one row per font, best first"""
    im = Image.open(img).convert("RGB"); W, H = im.size
    if box: im = im.crop(tuple(round(v / 100 * (W, H)[i % 2]) for i, v in enumerate(box)))
    im.save(f"{wk}/match_crop.png"); F = list(files(wk)); R = [(*f, r) for f, r in zip(F, render(F, text, wk, burn)) if r]; best = {}; ref = sorted(r[3][1] for r in R)[len(R) // 2]; seen = 0
    for turn in (0, -2.5, 2.5, -5, 5):     # tilted lettering: only when level did not give a clear answer
        if turn and seen and max(b[0] for b in best.values()) > .8: break
        t = im if not turn else im.rotate(turn, Image.BICUBIC, fillcolor=tuple(int(v) for v in np.median(np.asarray(im)[[0, -1]].reshape(-1, 3), 0))); A = []
        for m, a, u in masks(t):
            if not .45 < a / ref < 2.2: continue
            f = fit(m, max(40, round(HT * a)))
            if not any(g.shape == f.shape and np.abs(g - f).mean() < .012 for g, *_ in A): A.append((f, a, u))     # same letters found twice
        seen += len(A)
        for k, w, p, r in R:
            for a, asp, u in A:
                if u * math.exp(-1.2 * abs(math.log(r[1] / asp))) <= best.get(k, (0,))[0]: continue
                b = fit(r[0], a.shape[1]); s = (1 - np.abs(a - b).sum() / (a + b).sum()) * math.exp(-1.2 * abs(math.log(r[1] / asp))) * u
                if s > best.get(k, (0,))[0]: best[k] = (float(s), k, w, r[0])
    if not best: raise look.Bad("แยกตัวหนังสือออกจากภาพไม่ได้ ครอปให้เหลือบรรทัดเดียวและเว้นขอบรอบตัวหนังสือนิดหนึ่ง และเช็กว่าพิมพ์ข้อความตรงกับในภาพ")
    L = sorted(best.values(), reverse=True)[:top]; sheet(im, L, f"{wk}/match.png"); return L
def sheet(im, L, out):
    W, rh = 1100, 150; im = im.resize((W, max(1, round(im.height * W / im.width)))) if im.height / im.width < .6 else im.resize((round(im.width * 500 / im.height), 500)); o = Image.new("RGB", (W, im.height + 30 + rh * len(L)), "#ffffff"); o.paste(im, ((W - im.width) // 2, 0)); d = ImageDraw.Draw(o); lab = ImageFont.truetype(look.fontfile("kanit", "medium", "."), 24)
    for i, (_, k, w, p) in enumerate(L):
        y = im.height + 30 + i * rh; g = Image.fromarray(255 - p * 255).convert("L"); z = min((W - 60) / g.width, 88 / g.height)
        d.text((20, y), f"{i + 1}. {k} {w}", font=lab, fill="#888"); o.paste(g.resize((round(g.width * z), round(g.height * z)), Image.LANCZOS), (30, y + 42))
    o.save(out)
