"""Look of the headline and subtitles: fonts, presets, options, and the ASS file libass burns in."""
import os, re, struct, glob, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); FD = os.path.join(HERE, "..", "fonts")
FONTS = dict([("kanit", "Kanit มาตรฐาน อ่านชัด"), ("prompt", "Prompt กลมทันสมัย"), ("mitr", "Mitr หนานุ่ม เป็นมิตร"), ("noto-sans-thai", "Noto Sans Thai เรียบ เป็นกลาง"),
    ("ibm-plex-sans-thai", "IBM Plex Sans Thai มืออาชีพ"), ("anuphan", "Anuphan เรียบบาง มินิมอล"), ("sarabun", "Sarabun ทางการ"), ("k2d", "K2D โค้งมนสบายตา"),
    ("chakra-petch", "Chakra Petch เหลี่ยม เกม เทค"), ("bai-jamjuree", "Bai Jamjuree ใบจามจุรี ทันสมัย"), ("krub", "Krub สะอาด อ่านง่าย"), ("kodchasan", "Kodchasan กลมน่ารัก"),
    ("pridi", "Pridi มีหัว คลาสสิก"), ("noto-serif-thai", "Noto Serif Thai หรู นิตยสาร"), ("fahkwang", "Fahkwang หรู แฟชั่น"), ("chonburi", "Chonburi ป้ายโปสเตอร์ย้อนยุค"),
    ("pattaya", "Pattaya พู่กันหนา สนุก"), ("itim", "Itim ลายมือกลม"), ("mali", "Mali ลายมือเด็ก"), ("sriracha", "Sriracha ลายมือเขียนเร็ว"), ("charm", "Charm อ่อนช้อย งานพิธี"),
    ("line-seed", "LINE Seed กลมหนา ทันสมัย แบรนด์"), ("google-sans", "Google Sans เรียบกลม แอป เทค"), ("ekkamai-vibe", "Ekkamai Vibe บางร่วมสมัย"), ("noto-sans-thai-condensed", "Noto Sans แคบ พาดหัวยาว ๆ"),
    ("athiti", "Athiti เรียบนุ่ม อ่านสบาย"), ("koho", "KoHo เหลี่ยมมน เท่"), ("niramit", "Niramit เรียบสุภาพ"), ("thasadith", "Thasadith บางโปร่ง สุภาพ"),
    ("boon", "Boon เรียบ เว็บ อ่านชัด"), ("sawasdee", "Sawasdee กลมโปร่ง"), ("umpush", "Umpush โค้งมน บาง"), ("arundina-sans", "Arundina Sans กว้าง มีหัว"),
    ("noto-sans-thai-looped", "Noto Sans มีหัว ทางการ อ่านง่าย"), ("ibm-plex-sans-thai-looped", "IBM Plex มีหัว มืออาชีพ"), ("garuda", "Garuda มีหัว แบบข่าวเก่า"), ("loma", "Loma มีหัว หน้าจอยุคแรก"),
    ("waree", "Waree มีหัว ตัวกว้าง"), ("laksaman", "Laksaman มีหัว เอกสารราชการ"), ("maitree", "Maitree มีหัว อบอุ่น หนังสือ"), ("taviraj", "Taviraj มีหัว หรู บทความ"),
    ("trirong", "Trirong มีหัว เส้นหนาบาง นิตยสาร"), ("kinnari", "Kinnari มีหัว หนังสือพิมพ์"), ("norasi", "Norasi มีหัว ตำราเรียน"), ("arundina-serif", "Arundina Serif มีหัว หนังสือ"),
    ("wannakadee", "Wannakadee ไม่มีหัว มีเชิง วรรณกรรม"), ("noto-serif-thai-condensed", "Noto Serif แคบ หรู โปสเตอร์หนัง"), ("playpen-sans-thai", "Playpen ลายมือน่ารัก หนาได้"), ("purisa", "Purisa ลายมือตัวบรรจง"),
    ("boonbaan", "BoonBaan ลายมือบ้าน ๆ"), ("boonjot", "BoonJot ลายมือจดโน้ต"), ("boontook", "BoonTook หนาจัด แน่น"),
    ("charmonman", "Charmonman ลายมือวิจิตร"), ("srisakdi", "Srisakdi ไทยโบราณ อาลักษณ์"), ("tlwg-typewriter", "Typewriter พิมพ์ดีดเก่า"), ("tlwg-typist", "Typist พิมพ์ดีดบาง"),
    ("tlwg-typo", "Typo พิมพ์ดีดเรียบ"), ("arundina-mono", "Arundina Mono ช่องเท่า โค้ด")])
COLORS = {"ขาว": "FFFFFF", "ดำ": "000000", "ส้ม": "FF8C1A", "เหลือง": "FFE600", "แดง": "FF3B30", "เขียว": "34E07A", "ฟ้า": "4CC9FF", "น้ำเงิน": "1F5BFF", "ชมพู": "FF7EB6", "ม่วง": "9B5CFF", "ครีม": "FFF3D6", "เทา": "8A8A8A", "น้ำตาล": "7A4A24", "ทอง": "E8B84A"}
_t = dict(font="kanit", weight="bold", size=1.0, color="FFFFFF", accent="FF8C1A", stroke=2.0, stroke_color="000000", shadow=1.0, shadow_blur=0.0, shadow_color="000000", shadow_opacity=60.0, box="none", box_opacity=75.0, box_round=25.0, y="auto")
BASE = {f"sub.{k}": v for k, v in _t.items()} | {f"head.{k}": v for k, v in _t.items()} | {"head.weight": "black", "head.stroke": 2.7, "head.color2": "same", "head.seconds": 5.0, "head.tilt": 0.0, "head.fade": "off", "cut.gap": 0.0}
PRESETS = {     # A-L minimal, M-X playful (headline only: their subs stay plain white in the headline font)
    "clean": ("A", "คลีน", {"sub.size": 0.92, "sub.stroke": 1.6, "head.size": 0.9, "head.weight": "bold", "head.stroke": 2, "sub.accent": "FFD24A", "head.accent": "FFD24A"}),
    "minimal": ("B", "มินิมอล", {"sub.accent": "FFE08A", "head.accent": "FFE08A", "sub.font": "anuphan", "sub.weight": "medium", "sub.size": 0.86, "sub.stroke": 0, "sub.shadow": 1, "sub.shadow_blur": 3, "sub.shadow_opacity": 90, "head.font": "anuphan", "head.weight": "bold", "head.size": 0.82, "head.stroke": 0, "head.shadow": 1, "head.shadow_blur": 5, "head.shadow_opacity": 90, "head.fade": "on"}),
    "box": ("C", "กล่องดำ", {"sub.font": "prompt", "sub.box": "000000", "sub.stroke": 0, "sub.shadow": 0, "sub.size": 0.84, "head.font": "prompt", "head.weight": "bold", "head.box": "000000", "head.box_opacity": 70, "head.stroke": 0, "head.shadow": 0, "head.size": 0.82, "sub.box_opacity": 62, "sub.accent": "FFD24A", "head.accent": "FFD24A"}),
    "paper": ("D", "กล่องขาว", {"sub.stroke": 0, "head.stroke": 0, "sub.shadow": 0, "head.shadow": 0, "sub.font": "line-seed", "head.font": "line-seed", "sub.color": "1A1A1A", "head.color": "1A1A1A", "sub.accent": "C2410C", "head.accent": "C2410C", "sub.box": "FFFFFF", "head.box": "FFFFFF", "sub.box_opacity": 94, "head.box_opacity": 94, "sub.box_round": 35, "head.box_round": 35, "sub.size": 0.8, "head.weight": "bold", "head.size": 0.8}),
    "luxury": ("E", "หรูทอง", {"sub.font": "noto-serif-thai", "head.font": "noto-serif-thai", "sub.stroke": 1.5, "head.stroke": 1.5, "sub.stroke_color": "2A1608", "head.stroke_color": "2A1608", "sub.shadow_blur": 5, "head.shadow_blur": 5, "sub.accent": "FFD24A", "head.accent": "FFD24A", "sub.size": 0.93, "head.size": 1.05, "head.y": 21, "head.seconds": 6}),
    "cinema": ("F", "หนัง", {"sub.font": "noto-serif-thai-condensed", "head.font": "noto-serif-thai-condensed", "sub.stroke": 0, "head.stroke": 0, "sub.shadow": 1, "head.shadow": 1, "sub.shadow_blur": 7, "head.shadow_blur": 7, "sub.shadow_opacity": 100, "head.shadow_opacity": 100, "sub.accent": "FFD24A", "head.accent": "FFD24A", "sub.y": 78, "sub.size": 0.95, "head.weight": "bold", "head.size": 1.0, "head.fade": "on"}),
    "modern": ("G", "โมเดิร์น", {"sub.stroke": 0.8, "head.stroke": 0.8, "sub.stroke_color": "1A1A1A", "head.stroke_color": "1A1A1A", "sub.shadow": 1, "head.shadow": 1, "sub.shadow_blur": 5, "head.shadow_blur": 5, "sub.shadow_opacity": 85, "head.shadow_opacity": 85, "sub.font": "noto-sans-thai", "head.font": "noto-sans-thai", "sub.accent": "FFE08A", "head.accent": "FFE08A", "sub.size": 0.86, "head.weight": "black", "head.size": 0.92}),
    "quote": ("H", "คำคม", {"sub.stroke": 0.8, "head.stroke": 0.8, "sub.stroke_color": "1A1A1A", "head.stroke_color": "1A1A1A", "sub.shadow": 1, "head.shadow": 1, "sub.shadow_blur": 5, "head.shadow_blur": 5, "sub.shadow_opacity": 85, "head.shadow_opacity": 85, "sub.font": "trirong", "head.font": "trirong", "sub.color": "FFF9EC", "head.color": "FFF9EC", "sub.accent": "FFD98A", "head.accent": "FFD98A", "sub.weight": "medium", "sub.size": 0.86, "head.weight": "bold", "head.size": 0.88, "head.fade": "on"}),
    "cafe": ("I", "คาเฟ่", {"sub.stroke": 0, "head.stroke": 0, "sub.shadow": 0, "head.shadow": 0, "sub.font": "maitree", "head.font": "maitree", "sub.color": "5A3A22", "head.color": "5A3A22", "sub.accent": "B5541C", "head.accent": "B5541C", "sub.box": "FFF3D6", "head.box": "FFF3D6", "sub.box_opacity": 92, "head.box_opacity": 92, "sub.box_round": 45, "head.box_round": 45, "sub.size": 0.82, "head.weight": "bold", "head.size": 0.82}),
    "round": ("J", "นุ่ม", {"sub.stroke": 0.8, "head.stroke": 0.8, "sub.stroke_color": "1A1A1A", "head.stroke_color": "1A1A1A", "sub.shadow": 1, "head.shadow": 1, "sub.shadow_blur": 5, "head.shadow_blur": 5, "sub.shadow_opacity": 85, "head.shadow_opacity": 85, "sub.font": "kodchasan", "head.font": "kodchasan", "sub.accent": "FFC9DA", "head.accent": "FFC9DA", "sub.size": 0.86, "head.weight": "bold", "head.size": 0.88}),
    "tech": ("K", "เทค", {"sub.stroke": 0, "head.stroke": 0, "sub.shadow": 0, "head.shadow": 0, "sub.font": "google-sans", "head.font": "google-sans", "sub.accent": "9BE7FF", "head.accent": "9BE7FF", "sub.box": "0F172A", "head.box": "0F172A", "sub.box_opacity": 72, "head.box_opacity": 72, "sub.box_round": 60, "head.box_round": 60, "sub.size": 0.82, "head.weight": "bold", "head.size": 0.82}),
    "hand": ("L", "ลายมือ", {"sub.stroke": 0.8, "head.stroke": 0.8, "sub.stroke_color": "1A1A1A", "head.stroke_color": "1A1A1A", "sub.shadow": 1, "head.shadow": 1, "sub.shadow_blur": 5, "head.shadow_blur": 5, "sub.shadow_opacity": 85, "head.shadow_opacity": 85, "sub.font": "itim", "head.font": "itim", "sub.accent": "FFE08A", "head.accent": "FFE08A", "sub.size": 0.9, "head.weight": "bold", "head.size": 0.92}),
    "bold": ("M", "เด่น", {"sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "medium", "sub.size": 0.86, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.size": 0.84, "head.stroke": 3.2, "head.color2": "FFDD33", "head.accent": "FFDD33", "head.shadow": 1.5}),
    "yellow": ("N", "เหลืองจัด", {"sub.font": "mitr", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "medium", "sub.size": 0.86, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.font": "mitr", "head.weight": "medium", "head.color": "1F1A10", "head.accent": "C2410C", "head.box": "FFDC4A", "head.box_opacity": 100, "head.stroke": 0, "head.shadow": 0, "head.tilt": 0, "head.size": 0.84}),
    "cute": ("O", "น่ารัก", {"sub.font": "mali", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "bold", "sub.size": 0.86, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.font": "mali", "head.weight": "bold", "head.color": "B8487A", "head.accent": "7A5BC4", "head.box": "FFFFFF", "head.box_opacity": 95, "head.box_round": 60, "head.stroke": 0, "head.shadow": 0, "head.tilt": 1, "head.size": 0.84}),
    "news": ("P", "ข่าวด่วน", {"sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "medium", "sub.size": 0.84, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.stroke": 0, "head.shadow": 0, "head.box": "B3202A", "head.box_opacity": 100, "head.box_round": 0, "head.accent": "FFDD55", "head.size": 0.84, "head.weight": "bold"}),
    "neon": ("Q", "นีออน", {"sub.font": "chakra-petch", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "bold", "sub.size": 0.86, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.font": "chakra-petch", "head.stroke": 1.5, "head.shadow": 0, "head.shadow_blur": 5, "head.shadow_opacity": 70, "head.weight": "bold", "head.stroke_color": "7A0A5C", "head.shadow_color": "FF2BD6", "head.accent": "FFE98A", "head.size": 0.92}),
    "gaming": ("R", "เกมมิ่ง", {"sub.font": "chakra-petch", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "bold", "sub.size": 0.86, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.font": "chakra-petch", "head.weight": "bold", "head.color": "7BE495", "head.color2": "FFFFFF", "head.accent": "FFE27A", "head.stroke": 2.8, "head.shadow": 1.5, "head.tilt": 0, "head.size": 0.94}),
    "retro": ("S", "ย้อนยุค", {"sub.font": "chonburi", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "medium", "sub.size": 0.76, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.font": "chonburi", "head.weight": "bold", "head.stroke": 0, "head.shadow": 0, "head.color": "7A1F12", "head.accent": "C2410C", "head.box": "FFE9BF", "head.box_opacity": 100, "head.box_round": 15, "head.size": 0.7}),
    "typewriter": ("T", "พิมพ์ดีด", {"sub.font": "tlwg-typewriter", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "bold", "sub.size": 0.74, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.stroke": 0, "head.shadow": 0, "head.font": "tlwg-typewriter", "head.color": "1E1A16", "head.accent": "B3261E", "head.box": "F4EEDD", "head.box_opacity": 95, "head.box_round": 0, "head.size": 0.66, "head.weight": "bold"}),
    "pastel": ("U", "พาสเทล", {"sub.font": "kodchasan", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "bold", "sub.size": 0.86, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.stroke": 0, "head.shadow": 0, "head.font": "kodchasan", "head.color": "5B3A8C", "head.accent": "D6336C", "head.box_opacity": 90, "head.box_round": 100, "head.box": "FFD9E8", "head.weight": "bold", "head.size": 0.82}),
    "sale": ("V", "โปรแรง", {"sub.font": "mitr", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "medium", "sub.size": 0.86, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.font": "mitr", "head.weight": "medium", "head.stroke": 0, "head.shadow": 0, "head.color": "FFFFFF", "head.accent": "FFDD55", "head.box": "CF2F3A", "head.box_opacity": 100, "head.tilt": 1.5, "head.size": 0.88}),
    "comic": ("W", "การ์ตูน", {"sub.font": "pattaya", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "medium", "sub.size": 0.94, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.font": "pattaya", "head.stroke_color": "2A3A7A", "head.weight": "bold", "head.color": "FFFFFF", "head.accent": "FFDD55", "head.stroke": 3, "head.shadow": 2.5, "head.shadow_color": "E8675A", "head.shadow_opacity": 100, "head.tilt": 1.5, "head.size": 0.98}),
    "sport": ("X", "สปอร์ต", {"sub.font": "boontook", "sub.color": "FFFFFF", "sub.accent": "FFFFFF", "sub.weight": "medium", "sub.size": 0.8, "sub.stroke": 1.6, "sub.stroke_color": "1A1A1A", "sub.shadow": 1, "sub.shadow_blur": 4, "sub.shadow_opacity": 70, "head.font": "boontook", "head.weight": "black", "head.stroke": 2.8, "head.color2": "FFFFFF", "head.accent": "FFA24A", "head.shadow": 2, "head.tilt": 2, "head.size": 0.82}),
}
RANGE = {"size": (.5, 2), "stroke": (0, 8), "shadow": (0, 10), "shadow_blur": (0, 10), "shadow_opacity": (0, 100), "box_opacity": (0, 100), "box_round": (0, 100), "tilt": (-15, 15), "gap": (0, .4)}

class Bad(Exception): pass
def value(k, v, wk):
    if k not in BASE: raise Bad(f"ไม่มีตัวเลือก {k}  ที่มี: {' '.join(BASE)}")
    n = k.split(".")[1]; v = str(v).strip()
    if n == "font":
        if v.lower().endswith((".ttf", ".otf")):
            d = os.path.join(wk, "userfonts"); os.makedirs(d, exist_ok=True); b = re.sub(r"[^\w.-]", "_", os.path.basename(v.replace("user:", "")))
            src = next((p for p in (v, os.path.join(d, b), os.path.join(FD, "user", b)) if os.path.isfile(p)), None)
            if not src: raise Bad(f"ไม่เจอไฟล์ฟอนต์ {b} ให้ผู้ใช้แนบไฟล์อีกครั้ง")
            if os.path.abspath(src) != os.path.abspath(os.path.join(d, b)): shutil.copy(src, os.path.join(d, b))
            meta(os.path.join(d, b)); return "user:" + b
        q = re.sub(r"[\s_]+", "-", v.lower())
        if q not in FONTS: raise Bad(f"ไม่มีฟอนต์ {v} ในสต็อก  ที่มี: {' '.join(FONTS)}  หรือแนบไฟล์ .ttf เอง")
        return q
    if n == "weight":
        if v not in ("medium", "bold", "black"): raise Bad("weight ใช้ medium bold black")
        return v
    if n in ("color", "accent", "stroke_color", "shadow_color", "box", "color2"):
        if n == "box" and v in ("none", "off", "ไม่มี"): return "none"
        if n == "color2" and v == "same": return v
        c = COLORS.get(v, v.lstrip("#")).upper()
        if not re.fullmatch(r"[0-9A-F]{6}", c): raise Bad(f"{k}: สีใช้ชื่อ ({' '.join(COLORS)}) หรือรหัส 6 ตัว เช่น FFE600")
        return c
    if n == "fade":
        if v not in ("on", "off"): raise Bad("fade ใช้ on off")
        return v
    if n == "seconds" and v == "all" or n == "y" and v == "auto": return v
    try: f = float(v)
    except ValueError: raise Bad(f"{k} ต้องเป็นตัวเลข")
    a, b = RANGE.get(n, (5, 95) if n == "y" else (0, 600))
    if not a <= f <= b: raise Bad(f"{k} ต้องอยู่ระหว่าง {a} ถึง {b}")
    return f
def parse(txt, wk, old=None):
    """'preset=box sub.size=1.2' -> diff dict. preset= starts over; anything else is added to `old`"""
    D = dict(old or {"preset": "clean"}); kv = re.findall(r"([\w.]+)=((?:/|user:|\w:[\\/])?[^=]*?\.(?:ttf|otf)|\S+)(?=\s|$)", txt, flags=re.I)
    if not kv: raise Bad("ไม่เจอตัวเลือกแบบ ชื่อ=ค่า")
    for k, v in kv:
        if k == "preset":
            v = next((p for p, q in PRESETS.items() if v.lower() == p or v.upper() == q[0] or v == q[1]), None)
            if not v: raise Bad("preset ที่มี: " + ", ".join(f"{q[0]}={p} ({q[1]})" for p, q in PRESETS.items()))
            D = {"preset": v}
    for k, v in kv:
        if k == "preset": continue
        if k.startswith("all."):
            for z in ("sub.", "head."): D[z + k[4:]] = value(z + k[4:], v, wk)
        else: D[k] = value(k, v, wk)
    return D
def full(D): return BASE | PRESETS[D["preset"]][2] | {k: v for k, v in D.items() if k != "preset"}
def line(D): return " ".join(f"{k}={v:g}" if isinstance(v, float) else f"{k}={v}" for k, v in D.items())

# ---------------------------------------------------------------- font files
_m = {}
def meta(path):
    """names + the metrics libass scales by (OS/2 win ascent/descent)"""
    if path in _m: return _m[path]
    try:
        b = open(path, "rb").read(); n = struct.unpack(">H", b[4:6])[0]; T = {b[12 + i * 16:16 + i * 16].decode("latin1"): struct.unpack(">II", b[20 + i * 16:28 + i * 16]) for i in range(n)}
        up = struct.unpack(">H", b[T["head"][0] + 18:T["head"][0] + 20])[0]; o = T["OS/2"][0]; wa, wd = struct.unpack(">HH", b[o + 74:o + 78])
        if wa + wd == 0: h = T["hhea"][0]; wa, wd = struct.unpack(">hh", b[h + 4:h + 8]); wd = -wd
        o = T["name"][0]; _, c, so = struct.unpack(">HHH", b[o:o + 6]); N = {}
        for i in range(c):
            p, e, l, nid, ln, of = struct.unpack(">6H", b[o + 6 + i * 12:o + 18 + i * 12]); s = b[o + so + of:o + so + of + ln]
            if nid in (1, 4, 6) and (p == 3 or nid not in N): N[nid] = s.decode("utf-16-be" if p in (0, 3) else "latin1", "ignore")
        from PIL import ImageFont
        f = ImageFont.truetype(path, 1000, layout_engine=ImageFont.Layout.BASIC); q = f.getbbox("บ", anchor="ls"); a = f.getbbox("ปี่", anchor="ls"); d = f.getbbox("กุ", anchor="ls")
        if bytes(f.getmask("ก")) == bytes(f.getmask("\uFFFE")): raise Bad(f"ฟอนต์ {os.path.basename(path)} ไม่มีตัวอักษรไทย")
    except Bad: raise
    except Exception as e: raise Bad(f"อ่านไฟล์ฟอนต์ {os.path.basename(path)} ไม่ได้ ใช้ได้เฉพาะ .ttf หรือ .otf")
    _m[path] = dict(f=f, full=N.get(4) or N.get(1), ps=N.get(6, ""), asc=wa / up, desc=wd / up, x=-q[1] / 1000, top=-a[1] / 1000, bot=d[3] / 1000); return _m[path]
def fontfile(k, w, wk):
    if k.startswith("user:"):
        return next((p for p in (os.path.join(wk, "userfonts", k[5:]), os.path.join(FD, "user", k[5:])) if os.path.isfile(p)), None) or (_ for _ in ()).throw(Bad(f"ไม่เจอไฟล์ฟอนต์ {k[5:]} ให้ผู้ใช้แนบอีกครั้ง"))
    return next(p for p in (os.path.join(FD, f"{k}_{x}.ttf") for x in (w, "bold")) if os.path.isfile(p))

# ---------------------------------------------------------------- drawing
bgr = lambda c: f"&H{c[4:6]}{c[2:4]}{c[0:2]}&"
al = lambda p: f"&H{round(255 * (1 - p / 100)):02X}&"
ts = lambda t: "%d:%02d:%05.2f" % (t // 3600, t % 3600 // 60, t % 60)
plain = lambda s: s.replace("*", "")
def lum(c): return sum(k * ((v / 12.92) if v <= .03928 else ((v + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))))
def contrast(a, b): a, b = sorted((lum(a), lum(b))); return (b + .05) / (a + .05)
def rrect(w, h, r):
    r = min(r, w / 2, h / 2); k = r * .45; p = lambda *a: " ".join(f"{v:.1f}" for v in a)
    return f"m {p(r, 0)} l {p(w - r, 0)} b {p(w - k, 0, w, k, w, r)} l {p(w, h - r)} b {p(w, h - k, w - k, h, w - r, h)} l {p(r, h)} b {p(k, h, 0, h - k, 0, h - r)} l {p(0, r)} b {p(0, k, k, 0, r, 0)}"

class Ass:
    def __init__(s, W, H, D, wk): s.W, s.H, s.S, s.wk, s.ev, s.used, s.warn = W, H, full(D), wk, [], {}, []; s.U = min(W, H)
    def text(s, who, rows, t0, t1, lay):
        g = lambda k: s.S[f"{who}.{k}"]; U, W, H = s.U, s.W, s.H; path = fontfile(g("font"), g("weight"), s.wk); m = meta(path); s.used[path] = m
        ref = meta(fontfile("kanit", "bold", s.wk))["x"]; up = H > W; bx = g("box") != "none"; rows = [r.replace("{", "(").replace("}", ")").replace("\\", "/") for r in rows]
        em = want = g("size") * U * ({"sub": .072, "head": .088 if up else .07}[who]) * ref / m["x"]     # same letter height in every font
        wid = max(m["f"].getlength(plain(r)) for r in rows) / 1000; px = .34 if bx else 0; em = min(em, W * .9 / (wid + 2 * px)); py = .14 if bx else 0
        lh = (m["top"] + m["bot"] + 2 * py) * em; pitch = lh + (.06 if bx else .02) * em; n = len(rows)
        y = g("y"); y = {"sub": .70 if up else .86, "head": .17 if up else .13}[who] * H if y == "auto" else y / 100 * H
        blk = lh + (n - 1) * pitch; y = max(blk / 2 + .02 * H, min(H - blk / 2 - .02 * H, y)); top = y - blk / 2
        tilt = g("tilt") if who == "head" else 0; rot = f"\\frz{tilt:g}\\org({W/2:.0f},{y:.0f})" if tilt else ""; fade = "\\fad(250,250)" if who == "head" and g("fade") == "on" else ""
        fs = em * (m["asc"] + m["desc"]); st = g("stroke") * U * .002; head = f"{ts(t0)},{ts(t1)},D,,0,0,0,,"
        for i, r in enumerate(rows):
            base = top + i * pitch + (py + m["top"]) * em; cy = base - m["asc"] * em + fs / 2
            c = g("color") if who == "sub" or i == 0 or g("color2") == "same" else g("color2")
            f = f"\\an5\\fn{m['full']}\\fs{fs:.2f}{rot}{fade}"
            if bx:
                w = (m["f"].getlength(plain(r)) / 1000 + 2 * px) * em
                s.ev.append(f"Dialogue: {lay},{head}{{\\an7\\pos({W/2 - w/2:.1f},{top + i*pitch:.1f}){rot}{fade}\\bord0\\shad0\\1c{bgr(g('box'))}\\1a{al(g('box_opacity'))}\\p1}}{rrect(w, lh, g('box_round') / 100 * lh / 2)}{{\\p0}}")
            if g("shadow") or g("shadow_blur"):
                o = g("shadow") * U * .002; sc = bgr(g("shadow_color"))
                s.ev.append(f"Dialogue: {lay + 1},{head}{{{f}\\pos({W/2 + o*.7:.1f},{cy + o:.1f})\\bord{st + g('shadow_blur') * U * .0008:.1f}\\shad0\\blur{g('shadow_blur') * U * .0016:.1f}\\1c{sc}\\3c{sc}\\alpha{al(g('shadow_opacity'))}}}{plain(r)}")
            t = re.sub(r"\*(.+?)\*", lambda k: f"{{\\1c{bgr(g('accent'))}}}{k[1]}{{\\1c{bgr(c)}}}", r)
            s.ev.append(f"Dialogue: {lay + 2},{head}{{{f}\\pos({W/2:.1f},{cy:.1f})\\bord{st:.1f}\\shad0\\1c{bgr(c)}\\3c{bgr(g('stroke_color'))}}}{t.replace('*', '')}")
        return em / want, (top, top + blk)
    def label(s, t):
        m = meta(fontfile("kanit", "bold", s.wk)); s.used[fontfile("kanit", "bold", s.wk)] = m; fs = s.U * .1; w = m["f"].getlength(t) / 1000 * fs / (m["asc"] + m["desc"]) + s.U * .05; h = s.U * .085; y = s.H - h
        s.ev += [f"Dialogue: 8,{ts(0)},{ts(9)},D,,0,0,0,,{{\\an7\\pos(0,{y:.0f})\\bord0\\shad0\\1c&H1A8CFF&\\p1}}{rrect(w, h, 1)}{{\\p0}}", f"Dialogue: 9,{ts(0)},{ts(9)},D,,0,0,0,,{{\\an5\\fn{m['full']}\\fs{fs:.1f}\\pos({w/2:.0f},{y + h/2:.0f})\\bord0\\shad0\\1c&H000000&}}{t}"]
    def judge(s):
        for w, th in (("sub", "ซับ"), ("head", "พาดหัว")):
            g = lambda k: s.S[f"{w}.{k}"]
            for c, nm in ((g("color"), "สีตัวหนังสือ"), (g("accent"), "สีคำเน้น")) + (((g("color2"), "สีบรรทัดสอง"),) if w == "head" and g("color2") != "same" else ()):
                if g("box") != "none" and g("box_opacity") >= 50 and g("stroke") < 1:
                    if contrast(c, g("box")) < 2.6: s.warn.append(f"{th}: {nm}กลืนกับสีกล่อง อ่านยาก")
                elif g("stroke") >= 1 and contrast(c, g("stroke_color")) < 1.9: s.warn.append(f"{th}: {nm}ใกล้กับสีขอบ อ่านยาก")
            if g("box") == "none" and g("stroke") < 1 and g("shadow_opacity") * (g("shadow") + g("shadow_blur")) < 100: s.warn.append(f"{th}: ไม่มีขอบ เงา หรือกล่อง ตัวหนังสืออาจจมไปกับภาพ")
    def save(s, d, name="subs.ass"):
        os.makedirs(f"{d}/fonts", exist_ok=True)
        for p in s.used:
            q = f"{d}/fonts/{os.path.basename(p)}"
            if not os.path.exists(q): shutil.copyfile(p, q)
        open(f"{d}/{name}", "w", encoding="utf-8").write(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {s.W}\nPlayResY: {s.H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\nStyle: D,Kanit,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + "\n".join(s.ev) + "\n")
    def wrong_fonts(s, log):
        """libass falls back silently: compare what it picked with what was asked"""
        got = re.findall(r"fontselect: \((.+?), \d+, \d+\) -> (\S+?),", log); ok = {m["full"].lower(): m["ps"].lower() for m in s.used.values()}
        return sorted({a for a, b in got if a.lower() in ok and os.path.basename(b).lower() != ok[a.lower()]})
