#!/usr/bin/env python3
"""Phone jump-cut kit. Work files go to ./mc_work
setup | listen VIDEO | build VIDEO EDIT [OUT] | check VIDEO
style [key=value ...] | samples VIDEO [HEADLINE] | fonts | match IMAGE "TEXT" [L,T,R,B in %] | preview VIDEO EDIT | pack"""
import sys, os, re, json, shutil, subprocess, hashlib, io, tarfile, difflib, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import look; WK = os.path.abspath("mc_work"); FPS = 30; LIMIT_MB = 28
MODEL_URL = "https://registry.npmjs.org/asr-thai-js/-/asr-thai-js-0.1.2.tgz"
MODEL_SHA = "9dc6dbf1e7ab60b1956e8c4f2d61b7164d7282a553c4cf034eb62510f5546f7e"
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "nack-mobile-cut")

def say(*a): print(*a, flush=True)
def pip(*p):
    for extra in ([], ["--break-system-packages"]):
        if subprocess.run([sys.executable, "-m", "pip", "install", "-q", *extra, *p], capture_output=True).returncode == 0: return
    sys.exit("ติดตั้งไม่ได้: %s  (เช็กว่าเปิด network access ใน Settings แล้ว)" % " ".join(p))
def need(mod, pkg):
    try: __import__(mod)
    except Exception: pip(pkg)
def ffmpeg():
    f = shutil.which("ffmpeg")
    if f and " ass " in subprocess.run([f, "-hide_banner", "-filters"], capture_output=True, text=True).stdout: return f
    need("imageio_ffmpeg", "imageio-ffmpeg"); import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
def model():
    d = os.path.join(CACHE, "typhoon"); on = os.path.join(d, "model.mini.onnx")
    ok = lambda: os.path.exists(on) and hashlib.sha256(open(on, "rb").read()).hexdigest() == MODEL_SHA
    if not ok():
        os.makedirs(d, exist_ok=True)
        try:
            import urllib.request
            b = urllib.request.urlopen(MODEL_URL, timeout=120).read()
        except Exception as e:
            r = subprocess.run(["npm", "pack", "asr-thai-js@0.1.2", "--silent"], cwd=d, capture_output=True, text=True, shell=os.name == "nt")
            p = os.path.join(d, "asr-thai-js-0.1.2.tgz")
            if not os.path.exists(p): sys.exit(f"โหลดตัวถอดเสียงไม่ได้ ({e}) เช็กว่าเปิด network access ใน Settings แล้ว")
            b = open(p, "rb").read()
        with tarfile.open(fileobj=io.BytesIO(b)) as t:
            for n in ("model.mini.onnx", "tokens.json"):
                q = os.path.join(d, f"{n}.{os.getpid()}"); open(q, "wb").write(t.extractfile("package/models/typhoon-asr-edge/" + n).read()); os.replace(q, os.path.join(d, n))
        if not ok(): sys.exit("ไฟล์ตัวถอดเสียงไม่ตรงกับที่ล็อกไว้ หยุดเพื่อความปลอดภัย")
    sys.path.insert(0, HERE); from typhoon import Typhoon
    return Typhoon(on, os.path.join(d, "tokens.json"))
def setup():
    need("numpy", "numpy"); need("onnxruntime", "onnxruntime"); need("PIL", "pillow"); os.makedirs(WK, exist_ok=True)
    f = ffmpeg(); m = model(); say("พร้อม  ffmpeg:", f, " cpu:", os.cpu_count()); return f, m

# ---------------------------------------------------------------- audio
def audio(ff, v, sr):
    import numpy as np
    r = subprocess.run([ff, "-v", "error", "-i", v, "-map", "0:a:0", "-ac", "1", "-af", f"aresample={sr}:async=1:first_pts=0", "-f", "f32le", "-"], capture_output=True)
    if not r.stdout: sys.exit("อ่านเสียงจากคลิปไม่ได้: " + r.stderr.decode(errors="ignore")[:300])
    return np.frombuffer(r.stdout, np.float32)
def env(x, sr=48000, h=480):
    """10 ms frames: broadband dB and 3-8 kHz (s/f hiss) dB"""
    import numpy as np
    n = len(x) // h; F = np.abs(np.fft.rfft(x[:n * h].reshape(n, h) * np.hanning(h), axis=1)) ** 2 / h; f = np.fft.rfftfreq(h, 1 / sr)
    db = lambda e: 10 * np.log10(e + 1e-9)
    return db(F[:, (f >= 100)].sum(1)), db(F[:, (f >= 3000) & (f < 8000)].sum(1))
def runs(m):
    import numpy as np
    d = np.diff(np.concatenate([[0], m.astype(int), [0]])); return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))
def speech(x, ref=None):
    """list of [start, end] seconds where someone is making sound; zero padding"""
    import numpy as np
    bb, hf = env(x); lv = lambda e: (np.percentile(e, 8), np.percentile(e, 92))
    (n, s), (hn, hs) = ref or (lv(bb), lv(hf)); thr = n + max(6, 0.48 * (s - n)); ht = hn + max(8, 0.84 * (hs - hn))
    m = (bb > thr) | ((hf > ht) & (bb > n + 0.2 * (s - n)))
    out = []
    for a, b in runs(m):
        if out and a - out[-1][1] < 6: out[-1][1] = b
        else: out.append([a, b])
    out = [[a, b] for a, b in out if b - a >= 5]
    for r in out:                                   # keep the hiss that opens s f kh th ch
        k = 0
        while k < 3 and r[0] > 0 and hf[r[0] - 1] > hn + 0.72 * (hs - hn): r[0] -= 1; k += 1
                                                    # let the last sound of a word decay
        k = 0
        while k < 4 and r[1] < len(bb) and bb[r[1]] > n + 0.2 * (s - n): r[1] += 1; k += 1
    return [[a / 100, b / 100] for a, b in out], bb, ((float(n), float(s)), (float(hn), float(hs)))

def transcribe(m, x16, isl):
    """read in 6-18 s windows that start and end in real pauses"""
    out = []; i = 0
    while i < len(isl):
        j = i; best = i
        g = -1
        while j < len(isl) and isl[j][1] - isl[i][0] < 18:
            gap = isl[j + 1][0] - isl[j][1] if j + 1 < len(isl) else 9
            if isl[j][1] - isl[i][0] > 6 and gap > g: g, best = gap, j
            elif g < 0: best = j
            j += 1
        if j == len(isl) and isl[-1][1] - isl[i][0] < 18: best = j - 1
        a, b = max(0, isl[i][0] - 0.15), isl[best][1] + 0.2
        out += m(x16[int(a * 16000):int(b * 16000)], a); i = best + 1
    return out

def listen(v):
    ff, m = setup(); x = audio(ff, v, 48000); isl, bb, lv = speech(x); tk = transcribe(m, audio(ff, v, 16000), isl)
    P = []
    for a, b in isl:                                # join sounds that belong to one breath
        if P and a - P[-1][1] < 0.13: P[-1][1] = b
        else: P.append([a, b])
    T = [[] for _ in P]
    for t, s in tk:
        k = min(range(len(P)), key=lambda i: max(P[i][0] - s - 0.06, s - P[i][1], 0)); T[k].append([t, s])
    keep = [i for i in range(len(P)) if T[i]]       # a sound without any word = breath, click, chair
    lost = [P[i] for i in range(len(P)) if not T[i] and P[i][1] - P[i][0] > .4]
    P = [dict(a=P[i][0], b=P[i][1], tk=T[i]) for i in keep]
    json.dump(lv, open(f"{WK}/levels.json", "w")); json.dump(P, open(f"{WK}/pieces.json", "w", encoding="utf-8"), ensure_ascii=False)
    tx = ["".join(t for t, _ in p["tk"]).strip() for p in P]; cps = [len(t) / max(.1, p["b"] - p["a"]) for t, p in zip(tx, P)]
    if not P: sys.exit("ไม่พบเสียงพูดในคลิปนี้")
    med = sorted(cps)[len(cps) // 2]; L = []
    for i, p in enumerate(P):
        f = []; q = tx[i].replace(" ", "")
        for j in range(i + 1, min(i + 9, len(P))):
            r = tx[j].replace(" ", ""); n = min(len(q), len(r))
            if n >= 5 and difflib.SequenceMatcher(None, q[:n], r[:n], autojunk=False).ratio() > .68: f.append(f"คล้ายข้อ {j}")
        if len(q) > 8 and cps[i] < .5 * med: f.append("ช้าผิดปกติ")
        L.append(f"{i} | {p['a']:.2f}-{p['b']:.2f} | {tx[i]}" + ("   <<" + ", ".join(f) + ">>" if f else ""))
    open(f"{WK}/listen.txt", "w", encoding="utf-8").write("\n".join(L)); say("\n".join(L))
    ow, oh, _, od = probe(ff, v); kbps = os.path.getsize(v) * 8 / 1000 / max(od, 1)
    if min(ow, oh) < 1000: say(f"!! คลิปที่ได้มาความละเอียดต่ำ ({ow}x{oh}, {kbps:.0f} kbps) มักเกิดจากส่งผ่าน LINE หรือแชท ซับจะคม แต่ภาพคนจะไม่คมกว่าต้นฉบับ แจ้งผู้ใช้")
    say(f"\nคลิปยาว {len(x)/48000:.1f} วิ  ช่วงที่มีเสียงพูด {sum(p['b']-p['a'] for p in P):.1f} วิ  ห้องเงียบ {lv[0][0]:.0f} dB เสียงพูด {lv[0][1]:.0f} dB")
    if lost: say("เสียงที่ถอดเป็นคำไม่ได้ (หัวเราะ ไอ เสียงรอบข้าง) ตัดออกแล้ว:", ", ".join(f"{a:.1f}-{b:.1f}" for a, b in lost))
    if lv[0][1] - lv[0][0] < 18: say("!! เสียงรบกวนเยอะ จุดตัดอาจไม่เนียน")

# ---------------------------------------------------------------- edit file -> cuts + subtitles
def norm(s): return re.sub(r"[\s*]", "", s)
def expand(s):
    """ตัวซ้ำ ๆ is spoken twice: give it length so timing stays right"""
    return re.sub(r"([\u0E00-\u0E7F]{1,8})ๆ", lambda m: m[1] + m[1][-4:], norm(s))
def parse(path):
    H, R = [], []
    for ln in open(path, encoding="utf-8-sig"):
        ln = ln.strip()
        if not ln or ln.startswith("#"): continue
        if ln.upper().startswith("HEAD"): H = [s.strip() for s in re.split(r"\s/\s|\\n", ln[4:].strip(" :")) if s.strip()]; continue
        m = re.match(r"(\d+)\s*\|\s*(.*)", ln)
        if not m: sys.exit("อ่านบรรทัดนี้ไม่ออก: " + ln)
        R.append((int(m[1]), [c.strip() for c in re.split(r"\s*/\s*", m[2]) if c.strip()]))
    return H, R
def bounds(p, chunks, bb, loud, hard):
    """time of every chunk border inside a piece, from the recogniser's own timing + the nearest dip in the sound"""
    raw, tm = "", []
    for k, (t, s) in enumerate(p["tk"]):
        c = norm(t); e = p["tk"][k + 1][1] if k + 1 < len(p["tk"]) else p["b"]
        for q in range(len(c)): raw += c[q]; tm.append(s + (e - s) * q / len(c))
    new = [expand(c.lstrip("-")) for c in chunks]; full = "".join(new); at = [None] * (len(full) + 1); at[0] = p["a"]; at[-1] = p["b"]
    for i, j, n in difflib.SequenceMatcher(None, full, raw, autojunk=False).get_matching_blocks():
        for q in range(n):
            if 0 < i + q < len(full): at[i + q] = max(p["a"], min(p["b"], tm[j + q]))
    ks = [i for i, t in enumerate(at) if t is not None]
    for u, w in zip(ks, ks[1:]):
        for q in range(u + 1, w): at[q] = at[u] + (at[w] - at[u]) * (q - u) / (w - u)
    out = [p["a"]]; n = 0
    for k in range(len(chunks) - 1):
        n += len(new[k]); t = at[n]; cut = chunks[k].startswith("-") != chunks[k + 1].startswith("-"); r = .16 if cut else .1
        i0, i1 = int(max(out[-1] + .08, t - r) * 100), int(min(p["b"] - .05, t + r) * 100)
        if i1 > i0: t = min(range(i0, i1 + 1), key=lambda i: bb[max(0, i - 1):i + 2].mean() + 90 * abs(i / 100 - t)) / 100
        if cut and bb[max(0, int(t * 100) - 1):int(t * 100) + 2].mean() > loud: hard.append(f"{chunks[k]} | {chunks[k + 1]}")
        out.append(max(t, out[-1] + .05))
    ratio = difflib.SequenceMatcher(None, full, raw, autojunk=False).ratio()
    return out + [p["b"]], ratio

def probe(ff, v):
    e = subprocess.run([ff, "-hide_banner", "-i", v], capture_output=True).stderr.decode(errors="ignore")
    l = next(x for x in e.splitlines() if "Video:" in x); w, h = map(int, re.search(r"[ ,](\d{2,5})x(\d{2,5})", l).groups())
    if re.search(r"rotation of -?90|rotate\s*:\s*(90|270)", e): w, h = h, w
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e); return w, h, ("arib-std-b67" in l or "smpte2084" in l), int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3])

# ---------------------------------------------------------------- style
def style_now():
    """(style, where it came from): this chat > baked into the skill > default"""
    for f, w in ((f"{WK}/style.txt", "แชทนี้"), (os.path.join(HERE, "..", "my_style.txt"), "ที่บันทึกไว้ใน Skill")):
        if os.path.isfile(f): return look.parse(open(f, encoding="utf-8").read(), WK), w
    return {"preset": "clean"}, None
def style(args):
    need("PIL", "pillow"); os.makedirs(WK, exist_ok=True); D, w = style_now()
    if args:
        D = look.parse(" ".join(args), WK, D); S = look.full(D); [look.fontfile(S[k + ".font"], S[k + ".weight"], WK) for k in ("sub", "head")]
        open(f"{WK}/style.txt", "w", encoding="utf-8").write(look.line(D)); w = "แชทนี้"
    if not w: say("ยังไม่เคยเลือกสไตล์ (ถามผู้ใช้ก่อนตัด)"); return
    say(f"สไตล์จาก{w}: {look.line(D)}"); A = look.Ass(1080, 1920, D, WK); A.judge(); [say("!!", x) for x in A.warn]
def tone(ff, hdr):
    if not hdr: return ""
    if " zscale " not in subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout: return None
    return "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv,"
def size(w, h): z = 1080 / min(w, h); return [int(round(d * z / 2) * 2) for d in (w, h)]     # always 1080: text stays sharp even on a small clip
def burn(ff, A, src, name):
    """one still with the text on it"""
    from PIL import Image
    A.ev = [e.replace("\\fad(250,250)", "") for e in A.ev]; A.save(WK, name + ".ass"); r = subprocess.run([ff, "-hide_banner", "-v", "info", "-i", src, "-vf", f"scale=out_range=tv:out_color_matrix=bt709,format=yuv444p,ass={name}.ass:fontsdir=fonts,scale=in_range=tv:in_color_matrix=bt709,format=rgb24", "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], cwd=WK, capture_output=True)
    for f in A.wrong_fonts(r.stderr.decode(errors="ignore")): say("!! ฟอนต์นี้เรียกไม่ขึ้น ใช้ตัวอื่นแทนไปแล้ว:", f)
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")
def still(ff, v):
    w, h, hdr, dur = probe(ff, v); W, H = size(w, h)
    subprocess.run([ff, "-v", "error", "-y", "-ss", f"{dur*.35:.2f}", "-i", v, "-frames:v", "1", "-vf", f"{tone(ff, hdr) or ''}scale={W}:{H}", f"{WK}/still.png"], check=True); return W, H
def grid(ims, n, out):
    from PIL import Image
    w, h = ims[0].size; sh = Image.new("RGB", (w * n, h * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims): sh.paste(im, (i % n * w, i // n * h))
    sh.save(out, quality=88); say("ภาพ:", out)
def samples(v, head):
    """every preset on the user's own picture, 12 to a page"""
    need("PIL", "pillow"); os.makedirs(WK, exist_ok=True); ff = ffmpeg(); W, H = still(ff, v); V = H > W; w, h = (540, round(540 * H / W)) if V else (854, round(854 * H / W))
    from PIL import Image; from concurrent.futures import ThreadPoolExecutor
    Image.open(f"{WK}/still.png").resize((w, h)).save(f"{WK}/small.png"); J = []
    for p, (l, th, _) in look.PRESETS.items():
        A = look.Ass(w, h, {"preset": p}, WK); A.text("head", head or ["พาดหัวของคุณ", "อยู่*ตรงนี้*"], 0, 9, 4); A.text("sub", ["ซับหน้าตา*แบบนี้*"], 0, 9, 0); A.label(f"{l} {th}"); A.save(WK); J.append((A, "sample_" + p))
    with ThreadPoolExecutor(min(4, os.cpu_count() or 2)) as ex: ims = list(ex.map(lambda a: burn(ff, a[0], "small.png", a[1]), J))
    for i in range(0, len(ims), 12): grid(ims[i:i + 12], 3 if V else 2, f"{WK}/samples-{i // 12 + 1}.jpg")
def fonts():
    """the font stock, 32 to a page"""
    need("PIL", "pillow"); os.makedirs(WK, exist_ok=True); ff = ffmpeg(); from PIL import Image; K = list(look.FONTS); rp = look.fontfile("kanit", "bold", WK); ref = look.meta(rp)
    for g in range(0, len(K), 32):
        k = K[g:g + 32]; W, H = 1400, 96 * math.ceil(len(k) / 2) + 20; n = g // 32 + 1; Image.new("RGB", (W, H), "#1c1c1e").save(f"{WK}/bg.png"); A = look.Ass(W, H, {"preset": "clean"}, WK); A.used[rp] = ref
        for i, f0 in enumerate(k):
            p = look.fontfile(f0, "bold", WK); m = look.meta(p); A.used[p] = m; x = 24 + (i % 2) * W // 2; y = 20 + i // 2 * 96
            for t, f, q, yy, c in ((f"{g+i+1}. {look.FONTS[f0]}", ref, 17, y + 14, "&H9A9A9A&"), ("เริ่มวันนี้ ดีที่สุด 123 Aa", m, 42 * ref["x"] / m["x"], y + 70, "&HFFFFFF&")):
                fs = q * (f["asc"] + f["desc"]); A.ev.append(f"Dialogue: 0,0:00:00.00,0:00:09.00,D,,0,0,0,,{{\\an4\\fn{f['full']}\\fs{fs:.1f}\\pos({x},{yy - f['asc']*q + fs/2:.1f})\\1c{c}}}{t}")
        burn(ff, A, "bg.png", "fonts").save(f"{WK}/fonts-{n}.png"); say("ภาพ:", f"{WK}/fonts-{n}.png")
    [say(f"{i+1} {n} : {look.FONTS[n]}") for i, n in enumerate(K)]
def match(img, text, box):
    """fonts closest to the lettering in a screenshot"""
    need("PIL", "pillow"); need("numpy", "numpy"); os.makedirs(WK, exist_ok=True); import match as mt; ff = ffmpeg(); L = mt.match(img, text, WK, lambda *a: burn(ff, *a), box)
    for i, (s, k, w, _) in enumerate(L): say(f"{i+1}. {k} weight={w}  เหมือน {s*100:.0f}/100  {look.FONTS[k]}")
    say("ภาพ:", f"{WK}/match.png", "(บนสุดคือภาพที่แนบมา)")
    if L[0][0] < .85: say("!! ไม่ชัวร์ว่าใช่ฟอนต์เดียวกัน อาจไม่มีในสต็อก หรือครอปไม่พอดี เปิดดูภาพแล้วเลือกตัวที่เหมือนที่สุดเอง")
def preview(v, edit):
    """quick still of the current style with the real headline and first subtitle"""
    need("PIL", "pillow"); os.makedirs(WK, exist_ok=True); ff = ffmpeg(); W, H = still(ff, v); head, R = parse(edit); D, _ = style_now(); A = look.Ass(W, H, D, WK)
    if head and look.full(D)["head.seconds"] != 0: A.text("head", head, 0, 9, 4)
    c = [c for _, ch in R for c in ch if not c.startswith("-")]; A.text("sub", [next((x for x in c if "*" in x), max(c[:12], key=len))], 0, 9, 0); A.judge(); burn(ff, A, "still.png", "preview").save(f"{WK}/preview.jpg", quality=90); say("ภาพ:", f"{WK}/preview.jpg"); [say("!!", x) for x in A.warn]
def pack():
    """the skill again, with this style (and the user's font) inside"""
    import zipfile
    D, w = style_now(); root = os.path.abspath(os.path.join(HERE, "..")); fs = {}
    if not w: sys.exit("ยังไม่ได้เลือกสไตล์")
    for d, _, f in os.walk(root):
        for n in f:
            if "__pycache__" not in d and n != "my_style.txt": fs["nack-mobile-cut/" + os.path.relpath(os.path.join(d, n), root).replace(os.sep, "/")] = os.path.join(d, n)
    for k in ("sub.font", "head.font"):
        u = look.full(D)[k]
        if u.startswith("user:"): fs["nack-mobile-cut/fonts/user/" + u[5:]] = look.fontfile(u, "bold", WK)
    with zipfile.ZipFile("nack-mobile-cut.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for a, p in sorted(fs.items()): z.write(p, a)
        z.writestr("nack-mobile-cut/my_style.txt", look.line(D))
    say(f"ได้ nack-mobile-cut.zip {os.path.getsize('nack-mobile-cut.zip')/2**20:.1f} MB  สไตล์: {look.line(D)}")

def overlay(W, H, head, subs, T):
    D, _ = style_now(); A = look.Ass(W, H, D, WK); S = A.S; hs = T if S["head.seconds"] == "all" else min(T, S["head.seconds"]); box = None
    if head and hs > 0:
        z, box = A.text("head", head, 0, hs, 4)
        if z < .75: A.warn.append("พาดหัวยาวไป ตัวเลยเล็กลง แบ่งบรรทัดด้วย / หรือตัดคำ")
    for a, b, s in subs:
        z, sb = A.text("sub", [s], a, b, 0)
        if z < .8: A.warn.append(f"ซับยาวไป ตัวจะเล็ก แบ่งด้วย / : {s}")
    if box and sb[0] < box[1] and box[0] < sb[1]: A.warn.append("พาดหัวทับซับ ขยับ head.y หรือ sub.y")
    A.judge(); A.save(WK); return A

def build(v, edit, out):
    ff, _ = setup(); import numpy as np
    P = json.load(open(f"{WK}/pieces.json", encoding="utf-8")); head, R = parse(edit); x = audio(ff, v, 48000); bb, _h = env(x); warn = []; hard = []; loud = np.percentile(bb, 92) - 12
    gap = look.full(style_now()[0])["cut.gap"] / 2; seg, subs, used = [], [], set()                 # seg = [frame in, frame out]
    for n, ch in R:
        if n >= len(P) or n in used: sys.exit(f"ข้อ {n} ไม่มี หรือใช้ซ้ำ")
        used.add(n); p = P[n]; bd, q = bounds(p, ch, bb, loud, hard)
        if q < .55: warn.append(f"ข้อ {n} ข้อความต่างจากเสียงมาก เช็กอีกที: {' / '.join(ch)}")
        for k, c in enumerate(ch):
            if c.startswith("-"): continue
            t0, t1 = bd[k], bd[k + 1]
            if gap and k == 0: t0 = max(t0 - gap, (P[n - 1]["b"] if n else 0) + .02)
            if gap and k + 1 == len(ch): t1 = min(t1 + gap, (P[n + 1]["a"] if n + 1 < len(P) else 1e9) - .02)
            a, b = math.floor(max(0, min(t0, bd[k])) * FPS), math.ceil(max(t1, bd[k + 1]) * FPS)
            if seg and 0 <= a - seg[-1][1] <= 2 or seg and a < seg[-1][1] <= b and a >= seg[-1][0]:
                off = sum(s[1] - s[0] for s in seg[:-1]) + max(a, seg[-1][0]) - seg[-1][0]; seg[-1][1] = b
            else: off = sum(s[1] - s[0] for s in seg); seg.append([a, b])
            subs.append([off / FPS, 0, c]); room = 0 if k + 1 < len(ch) else (P[n + 1]["a"] if n + 1 < len(P) else 1e9) - p["b"]
    warn += [f"ตัดตรงที่พูดติดกัน ฟังแล้วอาจสะดุด เก็บทั้งวลีหรือทิ้งทั้งข้อดีกว่า: {c}" for c in hard]
    if not seg: sys.exit("ไม่มีช่วงที่เก็บไว้เลย")
    w, h, hdr, dur = probe(ff, v); seg[-1][1] = min(seg[-1][1] + max(0, min(6, int(room * FPS) - 2)), int(min(dur, len(x) / 48000) * FPS)); T = sum(b - a for a, b in seg) / FPS
    for i, s in enumerate(subs): s[1] = subs[i + 1][0] if i + 1 < len(subs) else T
    W, H = size(w, h); A = overlay(W, H, head, subs, T); warn += A.warn
    warn += [f"ซับโผล่แวบเดียว: '{s}' เช็กว่าคำนี้อยู่ในข้อนั้นจริงไหม ถ้าอยู่จริงให้รวมกับท่อนข้าง ๆ" for a, b, s in subs if b - a < .3]
    f = 240; ramp = np.linspace(0, 1, f, dtype=np.float32); pcs = []
    for a, b in seg:
        y = x[a * 1600:b * 1600].copy(); y = np.pad(y, (0, (b - a) * 1600 - len(y)))
        y[:f] *= ramp; y[-f:] *= ramp[::-1]; pcs.append(y)
    y = np.concatenate(pcs); open(f"{WK}/voice.f32", "wb").write(y.tobytes())
    raw = ["-f", "f32le", "-ar", "48000", "-ac", "1", "-i", f"{WK}/voice.f32"]
    e = subprocess.run([ff, "-hide_banner", *raw, "-af", "ebur128", "-f", "null", "-"], capture_output=True).stderr.decode(errors="ignore")
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); gain = max(-12, min(24, -14 - lufs))
    sel = "+".join(f"between(n,{a},{b-1})" for a, b in seg)
    tn = tone(ff, hdr)
    if tn is None: tn = ""; warn.append("คลิปเป็น HDR แต่ตัวแปลงสีไม่มีในเครื่องนี้ สีอาจซีด")
    kb = int(min(9000, LIMIT_MB * 8192 / T - 170))
    vf = f"fps={FPS}:start_time=0,select='{sel}',setpts=N/{FPS}/TB,{tn}scale={W}:{H}:flags=lanczos,format=yuv420p,ass=subs.ass:fontsdir=fonts"
    cmd = [ff, "-hide_banner", "-nostats", "-v", "info", "-y", "-i", os.path.abspath(v), *raw, "-map", "0:v:0", "-map", "1:a", "-vf", vf, "-af", f"volume={gain:.1f}dB,alimiter=limit=0.84:level=0:attack=3:release=60",
           "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-maxrate", f"{kb}k", "-bufsize", f"{kb}k", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-frames:v", str(sum(b - a for a, b in seg)), "-movflags", "+faststart", os.path.abspath(out)]
    r = subprocess.run(cmd, cwd=WK, capture_output=True)
    if r.returncode: sys.exit("เรนเดอร์ไม่ผ่าน: " + r.stderr.decode(errors="ignore")[-800:])
    warn += [f"ฟอนต์นี้เรียกไม่ขึ้น ใช้ตัวอื่นแทนไปแล้ว: {f}" for f in A.wrong_fonts(r.stderr.decode(errors="ignore"))]
    json.dump(dict(subs=subs, seg=seg, T=T, head=head, gain=gain), open(f"{WK}/final.json", "w", encoding="utf-8"), ensure_ascii=False)
    say(f"เสร็จ {out}  {dur:.1f} -> {T:.1f} วิ  {len(seg)} ช่วง  {os.path.getsize(out)/2**20:.1f} MB  เสียง {lufs:.0f} -> -14 LUFS"); [say("!!", s) for s in warn]

def check(v):
    ff, m = setup(); F = json.load(open(f"{WK}/final.json", encoding="utf-8")); S = F["subs"]; from PIL import Image
    x = audio(ff, v, 48000); lv = json.load(open(f"{WK}/levels.json")); isl, _, _ = speech(x, [[e + F["gain"] for e in q] for q in lv]); tk = transcribe(m, audio(ff, v, 16000), isl)
    say("เสียงที่ได้ยินจริงในไฟล์ (เทียบกับซับ หาคำขาด/ซ้ำ):")
    for a, b, s in S: say(f"{a:6.2f} {s}  <-  {''.join(t for t, u in tk if a - .06 <= u < b - .06).strip()}")
    for p, q in zip(isl, isl[1:]):
        if q[0] - p[1] > .25: say(f"!! ยังเงียบ {q[0]-p[1]:.2f} วิ ที่ {p[1]:.2f}")
    k = [S[round(i * (len(S) - 1) / min(19, len(S) - 1))] for i in range(min(20, len(S)))] if len(S) > 1 else S; ims = []
    for a, b, _ in k:
        r = subprocess.run([ff, "-v", "error", "-ss", f"{(a+b)/2:.2f}", "-i", v, "-frames:v", "1", "-vf", "scale=270:-2", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True); ims.append(Image.open(io.BytesIO(r.stdout)).convert("RGB"))
    w, h = ims[0].size; n = 5 if h > w else 3; sh = Image.new("RGB", (w * n, h * math.ceil(len(ims) / n)))
    for i, im in enumerate(ims): sh.paste(im, (i % n * w, i // n * h))
    sh.save(f"{WK}/sheet.jpg", quality=85); say("ภาพตรวจ:", f"{WK}/sheet.jpg")

def main(a):
    c, n = (a[0] if a else ""), len(a)
    if c == "setup": setup()
    elif c == "listen" and n == 2: listen(a[1])
    elif c == "build" and n >= 3: build(a[1], a[2], a[3] if n > 3 else "final.mp4")
    elif c == "check" and n == 2: check(a[1])
    elif c == "style": style(a[1:])
    elif c == "samples" and n >= 2: samples(a[1], [t.strip() for t in a[2].split(" / ")] if n > 2 else None)
    elif c == "fonts": fonts()
    elif c == "match" and n >= 3:
        try: b = [float(x) for x in a[3].split(",")] if n > 3 else None
        except ValueError: b = []
        if b is not None and (len(b) != 4 or not (0 <= b[0] < b[2] <= 100 and 0 <= b[1] < b[3] <= 100)): sys.exit("กรอบเป็น % ของภาพ: ซ้าย,บน,ขวา,ล่าง เช่น 10,40,90,55")
        if not os.path.isfile(a[1]): sys.exit(f"ไม่เจอภาพ {a[1]}")
        match(a[1], a[2], b)
    elif c == "preview" and n == 3: preview(a[1], a[2])
    elif c == "pack": pack()
    else: sys.exit(__doc__)

if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    try: main(a)
    except look.Bad as e: sys.exit(str(e))
