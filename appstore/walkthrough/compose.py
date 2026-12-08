import json, subprocess, os, sys, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30
F600 = "/tmp/fontpkg/package/files/fredoka-latin-600-normal.woff"; F700 = "/tmp/fontpkg/package/files/fredoka-latin-700-normal.woff"
NIGHT = (58, 26, 63)
frames = json.load(open("frames.json")); dur = json.load(open("audio/durations.json"))
LINES = dict(l for l in __import__("narrate_lines").LINES)
LEAD, PAD = 0.35, 1.55
EXTRA = {"s1": 2.4, "s9": 1.6}                       # time for the title and end cards
def bg():
    g = np.zeros((H, W, 3), np.float32)
    top, mid, bot = np.array([255,233,199]), np.array([255,211,196]), np.array([247,198,218])
    for y in range(H):
        t = y / (H-1)
        g[y] = top + (mid-top)*(t/0.55) if t < 0.55 else mid + (bot-mid)*((t-0.55)/0.45)
    return Image.fromarray(g.astype(np.uint8))
BG = bg()
ICON = Image.open("icon.png").convert("RGB")
def rounded(im, r):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0,0,im.width-1,im.height-1), radius=r, fill=255); return m
def wrap(d, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=font) <= width: cur = t
        else: lines.append(cur); cur = w_
    lines.append(cur); return lines
def caption(img, text):
    d = ImageDraw.Draw(img); f = ImageFont.truetype(F600, 54)
    lines = wrap(d, text, f, 940); y = 1612 + (3 - len(lines)) * 34
    for ln in lines:
        d.text((W/2, y), ln, font=f, fill=NIGHT, anchor="mt"); y += 70
def header(img):
    small = ICON.resize((96, 96), Image.LANCZOS); shadowed(img, (W//2-198, 70, W//2-102, 166), 22, 8, 90); img.paste(small, (W//2 - 48 - 150, 64), rounded(small, 22))
    d = ImageDraw.Draw(img); d.text((W//2 - 30, 112), "Heather", font=ImageFont.truetype(F700, 66), fill=NIGHT, anchor="lm")
PH_H = 1300; PH_W = round(PH_H * 1206 / 2622); PH_X = (W - PH_W)//2; PH_Y = 210; BEZ = 16
def phone(screen):
    img = BG.copy(); header(img)
    sh = Image.new("RGBA", (W, H), (0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle((PH_X-BEZ+8, PH_Y-BEZ+18, PH_X+PH_W+BEZ+8, PH_Y+PH_H+BEZ+18), radius=78, fill=(90,30,60,70))
    img.paste(sh.filter(ImageFilter.GaussianBlur(18)), (0,0), sh.filter(ImageFilter.GaussianBlur(18)))
    ImageDraw.Draw(img).rounded_rectangle((PH_X-BEZ, PH_Y-BEZ, PH_X+PH_W+BEZ, PH_Y+PH_H+BEZ), radius=76, fill=(18,1,39))
    s = screen.resize((PH_W, PH_H), Image.LANCZOS); img.paste(s, (PH_X, PH_Y), rounded(s, 60))
    return img
def tap_layer(img, xy, t):
    """t from 0..1 over the tap: a soft violet dot with a white ring that grows a little"""
    x = PH_X + xy[0] * PH_W / 1206; y = PH_Y + xy[1] * PH_H / 2622
    r = 34 + 22 * min(1, t * 1.6); a = int(255 * (0.85 - 0.35 * t))
    lay = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(lay)
    d.ellipse((x-r, y-r, x+r, y+r), fill=(120,62,253, int(a*0.45)), outline=(255,255,255,a), width=7)
    out = img.convert("RGBA"); out.alpha_composite(lay); return out.convert("RGB")
def shadowed(img, box, r, blur, alpha):
    sh = Image.new("RGBA", (W, H), (0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle(box, radius=r, fill=(120,40,70,alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); img.paste(sh, (0,0), sh)
def card(title_lines, sub):
    img = BG.copy(); big = ICON.resize((440, 440), Image.LANCZOS); x0 = (W-440)//2
    shadowed(img, (x0, 510+22, x0+440, 510+440+22), 98, 26, 110)
    img.paste(big, (x0, 510), rounded(big, 98))
    d = ImageDraw.Draw(img); y = 1010
    for ln in title_lines: d.text((W/2, y), ln, font=ImageFont.truetype(F700, 88), fill=NIGHT, anchor="mt"); y += 118
    d.text((W/2, y + 20), sub, font=ImageFont.truetype(F600, 50), fill=(120, 60, 110), anchor="mt")
    return img
order = ["s1","s2","s3","s4","s5","s6","s7","s8","s9"]
os.makedirs("render", exist_ok=True); prev_last = None; audio = []; SR = 24000; times = []
for sc in order:
    D = LEAD + dur[sc] + PAD + EXTRA.get(sc, 0)
    st = [f for f in frames if f["scene"] == sc]
    states = [{"img": phone(Image.open("shots/" + f["file"]).convert("RGB")), "tap": f["tap"]} for f in st]
    if sc == "s1": states = [{"img": card(["Gentle brain games", "for every day"], "Big text · No rush · Fun with family"), "tap": None, "w": 2.6}] + states
    if sc == "s9": states = [{"img": card(["Enjoy your", "daily games!"], "Heather: Daily Brain Games"), "tap": None}]
    for s_ in states: caption(s_["img"], LINES[sc])
    fixed = sum(s_.get("w", 0) for s_ in states); free = [s_ for s_ in states if "w" not in s_]
    for s_ in free: s_["w"] = (D - fixed) / len(free)
    n = round(D * FPS); tmp = f"render/{sc}.tmp.mp4"
    ff = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
                           "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",tmp], stdin=subprocess.PIPE)
    bounds = np.cumsum([s_["w"] for s_ in states]); XF = 0.32; TAP = 0.85
    last = None
    for i in range(n):
        t = i / FPS; k = int(np.searchsorted(bounds, t, side="right")); k = min(k, len(states)-1)
        s_ = states[k]; start = bounds[k] - s_["w"]; end = bounds[k]
        img = s_["img"]
        if s_["tap"] and t > end - TAP: img = tap_layer(img, s_["tap"], (t - (end - TAP)) / TAP)
        # fade in from the previous screen (the previous scene's last picture at a scene's start)
        src = states[k-1]["img"] if k > 0 else prev_last
        if src is not None and t - start < XF:
            img = Image.blend(src, img, (t - start) / XF)
        ff.stdin.write(img.tobytes()); last = s_["img"]
    ff.stdin.close()
    if ff.wait() != 0: sys.exit("ffmpeg failed on " + sc)
    os.replace(tmp, f"render/{sc}.mp4"); prev_last = last
    # sound: lead silence, the line, then quiet until the scene ends
    a, sr = sf.read(f"audio/{sc}.wav"); assert sr == SR
    if sc == "s1": a = np.concatenate([np.zeros(int(2.4*SR)), a])
    seg = np.zeros(n * SR // FPS); s0 = int(LEAD * SR); seg[s0:s0+len(a)] = a[:len(seg)-s0]; audio.append(seg)
    times.append((sc, round(D, 2))); print(sc, round(D, 2), "s", flush=True)
sf.write("render/voice.wav", np.concatenate(audio), SR)
open("render/list.txt", "w").write("".join(f"file '{sc}.mp4'\n" for sc in order))
print("total", round(sum(d for _, d in times), 1))
