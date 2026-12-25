#!/usr/bin/env python3
"""Builds the world's surface textures. Usage: make_textures.py REPO_ROOT OUT_DIR [layer ...]
Per layer: <name>_c.webp (sRGB albedo) and <name>_d.webp, a 2x2 sheet of grey panels: normal X | normal Y / roughness | height+AO mix.
Everything tiles. Three layers use the original repo's own photos (herringbone, blueplank, ground1)."""
import sys, os, numpy as np, cv2
from scipy.spatial import cKDTree
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
N = 1024
ROOT, OUT = sys.argv[1], sys.argv[2]; ONLY = set(sys.argv[3:])
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); U, W_ = xx / N, yy / N
def rs(s): return np.random.RandomState(s)
def noise(seed, lo=2, hi=N/2, beta=2.0, ax=1.0, ay=1.0):
    f = np.fft.fftfreq(N) * N; fx, fy = np.meshgrid(f, f); m_ = 1 / max(ax, ay); ax, ay = ax * m_, ay * m_; k = np.hypot(fx * ay / ax, fy * ax / ay) if ax != ay else np.hypot(fx, fy); k[0, 0] = 1
    a = np.where((k >= lo) & (k <= hi), k ** (-beta / 2), 0); a[0, 0] = 0
    p = np.fft.ifft2(np.fft.fft2(rs(seed).randn(N, N)) * a).real; return ((p - p.mean()) / p.std()).astype(np.float32)
def n01(*a, **k): return np.clip(noise(*a, **k) * 0.22 + 0.5, 0, 1)
def blur(a, s):
    p = int(s * 3) + 1; b = np.pad(a, [(p, p), (p, p)] + [(0, 0)] * (a.ndim - 2), mode='wrap'); return cv2.GaussianBlur(b, (0, 0), s)[p:-p, p:-p]
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t):
    if np.ndim(t) == 2 and (np.ndim(a) == 3 or np.ndim(b) == 3 or np.shape(a) == (3,)): t = t[..., None]
    return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t
def col(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def fill(h): return np.ones((N, N, 3), np.float32) * col(h)
def worley(seed, n, warp=0, jitter=1.0):
    r = rs(seed); m = int(np.sqrt(n)); g = np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2)
    p = ((g + 0.5 + (r.rand(len(g), 2) - .5) * jitter) / m) % 1
    X, Y = U.copy(), W_.copy()
    if warp: X += noise(seed + 1, 3, 40) * warp; Y += noise(seed + 2, 3, 40) * warp
    d, i = cKDTree(p, boxsize=1).query(np.stack([X % 1, Y % 1], -1).reshape(-1, 2) % 1.0, k=2, workers=-1)
    return d[:, 0].reshape(N, N) * m, d[:, 1].reshape(N, N) * m, i[:, 0].reshape(N, N)
def bricks(rows, cols, off=0.5, gap=0.05, seed=0, warp=0.0, rnd=0.12, varw=0.0):
    """returns id, sdf-ish edge distance (in row heights), local u v"""
    X, Y = U.copy(), W_.copy()
    if warp: X += noise(seed + 5, 4, 60) * warp; Y += noise(seed + 6, 4, 60) * warp
    Y = (Y % 1) * rows; r = np.floor(Y).astype(int); fy = Y - r; asp = rows / cols
    rr = rs(seed); shift = (r % 2) * off if off else 0 * r
    if varw: shift = shift + rr.rand(rows)[r] * varw
    X = (X * cols + shift) % cols; c = np.floor(X).astype(int); fx = X - c
    hx, hy = asp / 2 - gap / 2, .5 - gap / 2
    qx, qy = np.abs(fx - .5) * asp - hx + rnd, np.abs(fy - .5) - hy + rnd
    d = -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rnd)
    return r * cols + c, d, fx, fy
def rnd_id(ids, seed): return rs(seed).rand(int(ids.max()) + 1).astype(np.float32)[ids]
def cracks(seed, n, w=0.02, cover=0.5):
    a, b, _ = worley(seed, n, warp=0.012); e = sm(w, 0, b - a) ; return e * sm(cover, cover + .25, n01(seed + 9, 2, 8))
def save(name, albedo, height, rough, strength, ao=None):
    """strength: height units to normal slope"""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength; dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    l = 1 / np.sqrt(dx * dx + dy * dy + 1); nx, ny = -dx * l, dy * l
    if ao is None: ao = np.clip(1 - np.maximum(blur(height, 9) - height, 0) * 1.6 / (height.std() * 4 + 1e-3), .25, 1)
    alb = np.clip(albedo, 0, 1) * (0.55 + 0.45 * ao[..., None])
    h = height - np.percentile(height, 1); h = np.clip(h / (np.percentile(h, 99) + 1e-6), 0, 1)
    put(name, alb, nx, ny, rough, h)
def put(name, alb, nx, ny, rough, h, kc=140, kd=205):
    """encode at the best quality that fits the per-file size cap (KB)"""
    s = np.block([[nx * .5 + .5, ny * .5 + .5], [np.clip(rough, 0.03, 1), h]])
    for img, fn, cap in ((alb, f'{OUT}/{name}_c.webp', kc), (s, f'{OUT}/{name}_d.webp', kd)):
        im = Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8))
        for q in (84, 74, 64, 52, 40, 28, 18, 10, 5):
            im.save(fn, quality=q, method=5)
            if os.path.getsize(fn) < cap * 1024: break
        print(fn.split('/')[-1], 'q', q, os.path.getsize(fn) // 1024, 'KB', flush=True)
def photo(path, flat=0.6, sig=90):
    a = np.asarray(Image.open(path).convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
    m = blur(a.mean(2), sig); return a * (m.mean() / m)[..., None] ** flat
def tileable(a, w=0.12):
    """cross-fade the borders with a half-shifted copy"""
    b = np.roll(a, (N // 2, N // 2), (0, 1)); e = np.minimum(np.minimum(U, 1 - U), np.minimum(W_, 1 - W_)) + noise(3, 6, 80) * .012
    t = sm(0.01, w, e)[..., None]; out = a * t + b * (1 - t); return out

def asphalt(cracked):
    g1, g2, gi = worley(1, 26000, jitter=1); st = rnd_id(gi, 4); agg = np.clip(1 - g1 * 1.25, 0, 1)
    fine = noise(5, 90, 512, .4); big = noise(6, 1, 9, 2.2)
    h = agg * (.35 + .65 * st) * .5 + fine * .06
    c = fill('6d6965') * (0.80 + .34 * (st * agg))[..., None] + (fine * .022)[..., None] + (big * .018)[..., None]
    c = mix(c, col('a69f92'), (st > .965) * agg * .55)      # a few pale stones
    oil = sm(.62, .8, n01(8, 1, 7)); c = c * (1 - .16 * oil[..., None])
    r = .86 + fine * .03 - oil * .12
    if cracked:
        k = np.maximum(cracks(11, 30, .035, .42), cracks(15, 220, .05, .60)); sag = blur(k, 5)
        h = h - k * 1.3 - sag * .3; c = c * (1 - .72 * k[..., None]) * (1 - .14 * sag[..., None]); 
        # tar-sealed repair lines and a rectangular patch
        a, b, _ = worley(77, 6, warp=.02); tar = sm(.035, .022, b - a) * sm(.35, .45, n01(78, 1, 5)); c = mix(c, col('232324'), tar * .85); h = mix(h, .45 + h * .1, tar); r = mix(r, .55, tar)
    save('asphalt_worn' if cracked else 'asphalt', c, blur(h, .6), r, 2.6)
def paving():
    i, d, fx, fy = bricks(6, 6, off=0.0, gap=.035, seed=3, rnd=.03, warp=.0008); t = rnd_id(i, 5); t2 = rnd_id(i, 6); e = sm(0, .035, d)
    f = noise(9, 60, 512, .6); b = noise(10, 2, 30, 2); chip = sm(.72, .8, n01(12, 20, 120, 1.4)) * sm(.10, .0, d)
    c = mix(col('a79c8a'), col('b9ab93'), t) * (.90 + .16 * t2)[..., None] + (f * .022 + b * .022)[..., None]
    c = mix(c, col('9b7f69'), (t2 > .88) * .35); c = mix(col('7d7364'), c, e); dirt = sm(.55, .8, n01(13, 3, 40)); c = c * (1 - .17 * dirt[..., None])
    for s in range(26):
        r = rs(200 + s); q = np.hypot((U - r.rand() + .5) % 1 - .5, (W_ - r.rand() + .5) % 1 - .5); c = c * (1 - .28 * sm(.006 + .003 * r.rand(), .004, q)[..., None])  # gum
    k = cracks(21, 14, .012, .55); c = c * (1 - .5 * k[..., None])
    h = e * 1.0 + (t - .5) * .18 + f * .025 + b * .03 - k * .5 - chip * .6 + (fx - .5) * (t2 - .5) * .25
    save('paving', c, blur(h, .8), .80 + f * .03 - (1 - e) * -.12, 3.2)
def setts():
    i, d, fx, fy = bricks(20, 20, off=.5, gap=.10, seed=8, rnd=.16, warp=.0035); t = rnd_id(i, 5); t2 = rnd_id(i, 6); e = sm(0, .12, d); dome = sm(0, .45, d)
    f = noise(9, 60, 512, .5); c = mix(col('8f857a'), col('b7aa97'), t) * (.85 + .25 * t2)[..., None] + (f * .03)[..., None]; c = mix(c, col('6f6a69'), (t2 > .8) * .5); c = mix(col('4c443a'), c, e)
    save('setts', c, blur(e * .8 + dome * .35 + (t - .5) * .3 + f * .03, .8), .74 + f * .04 + (1 - e) * .15, 3.0)
def herringbone():
    im = Image.open(f'{ROOT}/textures/abcpav.bmp').convert('RGB'); a = np.asarray(im.resize((N * 2, N * 2), Image.LANCZOS)).astype(np.float32) / 255
    # the 4096 photo tiles: keep it whole at 1K, sharpen, relight and lift the exposure
    a = np.asarray(im.resize((N, N), Image.LANCZOS)).astype(np.float32) / 255; g = a.mean(2); 
    lum = g / blur(g, 40); joint = sm(.62, .38, lum); joint = np.maximum(joint, 0); f = lum - blur(lum, 3)
    h = (1 - blur(joint, .8)) * 1.0 + blur(f, .5) * .5; c = a * 1.42 * (blur(g, 60).mean() / blur(g, 60))[..., None]
    c = c + (noise(4, 1, 8, 2) * .012)[..., None]; c = mix(c, c * np.array([1.05, 1.0, .93]), .8); polish = sm(.5, .7, n01(19, 2, 14))
    save('herringbone', c, h, .80 - polish * .16 + joint * .12 - np.clip(f, -.1, .1), 2.6)
def concrete():
    f = noise(9, 40, 512, .8); b = noise(10, 1, 20, 2.2); p1, _, _ = worley(31, 900, jitter=1); pit = sm(.12, .04, p1)
    st = blur(np.maximum(noise(32, 3, 200, 1.2, ay=.06), 0), 1); c = fill('a5a199') + (f * .018 + b * .035)[..., None]; c = c * (1 - .10 * np.clip(st, 0, 2)[..., None]) * (1 - .35 * pit[..., None]); k = cracks(35, 10, .010, .55); c *= (1 - .45 * k[..., None])
    save('concrete', c, blur(b * .10 + f * .05 - pit * .5 - k * .5, .7), .84 + f * .03, 2.0)
def plaster():
    tr = noise(41, 5, 200, 1.7, ax=1, ay=1); f = noise(42, 120, 512, .2); b = noise(43, 1, 14, 2.4); st = np.clip(noise(44, 4, 160, 1.3, ay=.05), 0, 2.5); k = cracks(45, 8, .009, .60)
    c = fill('e4dfd6') + (b * .022 + tr * .010 + f * .006)[..., None]; c = c * (1 - .055 * st[..., None]) * (1 - .4 * k[..., None])
    save('plaster', c, tr * .10 + f * .035 - k * .5, .86 + f * .02, 1.7)
def plaster_old():
    tr = noise(51, 5, 200, 1.6); f = noise(52, 100, 512, .3); st = np.clip(noise(54, 3, 160, 1.4, ay=.045), 0, 2.5); m = n01(55, 1, 26, 2.4); hole = sm(.80, .81, m + noise(56, 20, 200, 1.3) * .014); rim = blur(hole, 5) * (1 - hole)
    i, d, _, _ = bricks(20, 9, seed=5, gap=.14, rnd=.1, warp=.0025); e = sm(0, .12, d); t = rnd_id(i, 7)
    br = mix(col('9b8f7c'), mix(col('9a6549'), col('b98563'), t), e) + (f * .03)[..., None]; k = cracks(57, 16, .014, .48)
    c = fill('ddd6c8') + (tr * .016 + noise(58, 1, 9, 2.3) * .032 + f * .008)[..., None]; c = c * (1 - .10 * st[..., None]) * (1 - .5 * k[..., None]) * (1 + .05 * rim[..., None])
    c = mix(c, br * (.8 + .2 * e[..., None]), hole); h = mix(tr * .10 + f * .03 - k * .6 + 1.1, e * .45 + f * .08, hole)
    save('plaster_old', c, blur(h, .7), .88 + f * .02, 2.4)
def ashlar():
    i, d, fx, fy = bricks(8, 4, seed=6, gap=.045, rnd=.06, warp=.0018, varw=.35); t = rnd_id(i, 7); t2 = rnd_id(i, 8); e = sm(0, .06, d); f = noise(61, 40, 512, .9); p = noise(62, 6, 90, 1.6); ch = noise(63, 60, 300, .8, ax=.35, ay=1.3)
    er = sm(.74, .9, n01(64, 8, 90, 1.3)); c = mix(col('bfb097'), col('d6c9ae'), t) * (.88 + .2 * t2)[..., None] + (f * .03 + p * .03)[..., None]; c = mix(col('857862'), c, e); st = np.clip(noise(65, 3, 150, 1.4, ay=.05), 0, 2.5); c = c * (1 - .09 * st[..., None]) * (1 - .2 * er[..., None])
    save('ashlar', c, blur(e * 1.0 + (t - .5) * .35 + p * .09 + ch * .05 + f * .04 - er * .35, .7), .88 + f * .03, 3.4)
def rubble():
    a, b, i = worley(71, 64, warp=.010, jitter=.85); t = rnd_id(i, 7); t2 = rnd_id(i, 8); e = sm(.03, .16, b - a); f = noise(72, 40, 512, .9); p = noise(73, 5, 90, 1.7)
    c = mix(col('9d8c70'), col('c2b08f'), t) * (.78 + .32 * t2)[..., None] + (f * .035 + p * .035)[..., None]; c = mix(col('6f6352'), c, e)
    save('rubble', c, blur(e * 1.0 + sm(.03, .7, b - a) * .5 + (t - .5) * .4 + p * .14 + f * .05, .8), .90 + f * .03, 3.6)
def planks(blue):
    a = photo(f'{ROOT}/textures/blueplank.bmp'); g = a.mean(2); h = blur(g, .8) / blur(g, 30); a = a * 1.35
    if blue: c = mix(a, a * np.array([.72, 1.02, 1.28], np.float32), .55)
    else: c = np.repeat((np.clip(g * 1.35 / .52 * .62, 0, 1))[..., None], 3, 2) * np.array([1.03, 1., .95], np.float32)
    save('planks_blue' if blue else 'planks', c, np.clip(h, .25, 1.3), .70 + (1 - np.clip(g * 1.6, 0, 1)) * .22, 1.6)
def timber():
    a, _, _ = worley(81, 9, warp=.02); w = noise(82, 2, 60, 2, ax=1, ay=.10); g = np.sin((U * 9 + w * .35) * 6.283 * 3); f = noise(83, 60, 512, .5, ax=1, ay=.06); crack = sm(1.6, 2.4, noise(84, 8, 200, 1.0, ax=1, ay=.035))
    c = mix(col('6e4c31'), col('9a7049'), np.clip(g * .25 + .5 + w * .12, 0, 1)) + (f * .035)[..., None]; c = c * (1 - .6 * crack[..., None])
    save('timber', c, g * .06 + f * .06 - crack * .7, .76 + f * .04, 1.8)
def roof():
    rows, cols = 7, 12; X = U * cols; c = np.floor(X); fx = X - c; Y = W_ * rows + (c % 2) * 0.0; r = np.floor(Y); fy = Y - r; i = (r * cols + c).astype(int) % (rows * cols); t = rnd_id(i, 7); t2 = rnd_id(i, 8)
    pan = np.abs(fx - .5) * 2; prof = np.sqrt(np.clip(1 - (pan / .72) ** 2, 0, 1)); base = np.clip((pan - .72) / .28, 0, 1); h = prof * .9 + (fy + (t - .5) * .12) * .5 * (prof > 0) - (pan > .72) * .15 * (1 - base) + fy * .15
    edge = sm(.93, 1, fy) ; f = noise(91, 50, 512, .8); b = noise(92, 2, 60, 1.6); li = sm(.66, .8, n01(93, 10, 160, 1.2))
    k = mix(mix(col('a5472c'), col('c4693f'), t), col('87402c'), (t2 > .75) * .7) * (.88 + .2 * t2)[..., None] + (f * .03 + b * .025)[..., None]; k = mix(k, col('b7a888'), li * .30); k = k * (.45 + .55 * sm(0, .5, prof))[..., None] * (1 - .55 * edge[..., None]) * (.72 + .28 * sm(0, .12, fy))[..., None]
    save('roof', k, blur(h, 1.2), .82 + f * .04, 7.0, ao=np.ones((N, N)))
def brick():
    i, d, _, _ = bricks(26, 9, seed=12, gap=.13, rnd=.08, warp=.0012); t = rnd_id(i, 7); t2 = rnd_id(i, 8); e = sm(0, .10, d); f = noise(101, 50, 512, .7); p = noise(102, 3, 40, 2)
    c = mix(col('8f4f38'), col('b7704f'), t) * (.82 + .28 * t2)[..., None] + (f * .035)[..., None]; c = mix(c, col('6b463a'), (t2 < .12) * .6); c = mix(col('a99c87') + (p * .02)[..., None], c, e)
    save('brick', c, blur(e + (t - .5) * .25 + f * .06, .7), .87 + f * .03, 2.4)
def shutter():
    s = np.sin(W_ * 6.283 * 14); h = np.sign(s) * np.abs(s) ** .5; f = noise(111, 50, 512, .6); d = n01(112, 2, 60, 1.8); st = np.clip(noise(113, 4, 200, 1.2, ay=.05), 0, 2.5); rust = sm(.84, .92, d + noise(114, 30, 300, .8) * .02)
    c = fill('d2d0cb') * (1 - .09 * st)[..., None] + (f * .012)[..., None]; c = mix(c, col('7a452a') + (f * .05)[..., None], rust * .85)
    save('shutter', c * (.86 + .14 * (h * .5 + .5))[..., None], blur(h, 1.5) * .55, .50 + rust * .35 + f * .03, 3.2)
def metal():
    f = noise(121, 50, 512, .6); d = n01(122, 3, 90, 1.7); chip = sm(.86, .87, d + noise(124, 40, 300, .8) * .012); b = noise(123, 1, 9, 2.2); ed = blur(chip, 3) * (1 - chip)
    c = fill('dad8d3') + (b * .02 + f * .008)[..., None]; c = mix(c, col('6d4630') + (f * .06)[..., None], chip * .9); c = c * (1 - .25 * ed[..., None])
    save('metal', c, -chip * .5 + f * .02, .46 + chip * .4 + b * .03, 1.6)
def grass(seed=131):
    P = 96; M = N + 2 * P; r = rs(seed); img = np.zeros((M, M, 3), np.float32); img[:] = col('33391c'); hh = np.zeros((M, M), np.float32); hue = np.pad(n01(132, 2, 12, 2), P, mode='wrap')
    pal = [col(x) for x in ('4d6325', '5f7a2c', '6f8a35', '7f9340', '9a9b56', '576f2a')]
    n = 42000
    for k in range(n):
        x, y = r.rand(2) * N; L = r.uniform(12, 30); a = r.rand() * 6.283; z = k / n; dry = hue[int(y) + P, int(x) + P] + r.randn() * .12
        c = pal[r.randint(5)] if dry < .62 else (pal[4] if r.rand() < .55 else col('a89a5e')); c = c * (.45 + .72 * z) * r.uniform(.85, 1.12)
        dx, dy = np.cos(a) * L, np.sin(a) * L
        for ox in ((0, N) if x < P else (0, -N) if x > N - P else (0,)):
            for oy in ((0, N) if y < P else (0, -N) if y > N - P else (0,)):
                p = (int((x + ox + P) * 8), int((y + oy + P) * 8)); q = (int((x + ox + P + dx) * 8), int((y + oy + P + dy) * 8))
                if not (0 <= q[0] < M * 8 and 0 <= q[1] < M * 8): continue
                cv2.line(img, p, q, c.tolist(), 2, cv2.LINE_AA, 3); cv2.line(hh, p, q, float(z), 2, cv2.LINE_AA, 3)
    a, h = img[P:-P, P:-P], hh[P:-P, P:-P]; save('grass', a, blur(h, .7), .88 - h * .1, 1.7)
def dirt_grass():
    a = tileable(photo(f'{ROOT}/textures/ground1.bmp', .7, 120)); g = a.mean(2); green = np.clip((a[..., 1] - a[..., 0]) * 8, 0, 1)
    save('dirt_grass', a * np.array([1.05, 1.0, .88], np.float32), blur(g, 1) * .8 + blur(green, 2) * .5, .92 - green * .08, 2.4)
def gravel():
    a, b, i = worley(141, 5200, jitter=1); t = rnd_id(i, 3); t2 = rnd_id(i, 4); d = np.clip(1 - a * 1.2, 0, 1); f = noise(142, 60, 512, .4); c = mix(col('a99878'), col('d3c5a6'), t) * (.7 + .4 * t2)[..., None] * (.55 + .55 * d)[..., None] + (f * .02)[..., None]
    save('gravel', c, blur(np.sqrt(d) * (.5 + .5 * t), .8), .90 + f * .02, 3.0)
def travertine():
    i, d, _, _ = bricks(4, 2, off=.5, gap=.02, seed=9, rnd=.02); t = rnd_id(i, 7); e = sm(0, .018, d); w = noise(151, 2, 140, 1.8, ax=.25, ay=1.6); f = noise(152, 80, 512, .5); pit = sm(1.75, 2.1, noise(153, 20, 200, .9, ax=.35))
    c = mix(col('cdbb9c'), col('ddd0b6'), np.clip(w * .25 + .5, 0, 1)) * (.93 + .1 * t)[..., None] + (f * .008)[..., None]; c = c * (1 - .3 * pit[..., None]); c = mix(col('8d7f69'), c, e)
    save('travertine', c, blur(e * .7 - pit * .5 + f * .01, .8), .44 + pit * .3 + w * .03 + (1 - e) * .4, 2.0)
def fabric():
    k = np.sin(U * 6.283 * 170) * np.sin(W_ * 6.283 * 170); f = noise(161, 2, 40, 2.0, ax=1, ay=.3); d = n01(162, 1, 20, 2)
    save('fabric', fill('dedad2') * (1 - .10 * d - .04 * (k < 0) + f * .02)[..., None], f * .35 + k * .05, np.full((N, N), .93, np.float32), 1.2)
def palm_bark():
    rows, cols = 10, 6; Y = W_ * rows; r = np.floor(Y); X = (U + (r % 2) * .5 / cols + noise(171, 3, 20) * .004) * cols; fx = X - np.floor(X); fy = Y - r; i = (r * cols + np.floor(X) % cols).astype(int); t = rnd_id(i, 7)
    lip = 1 - np.abs(fx - .5) * 1.2; h = np.clip(lip - fy * .8 + .3, 0, 1.2) ; f = noise(172, 20, 512, .7, ax=1, ay=.12); c = mix(col('5a4836'), col('a08a6c'), np.clip(h, 0, 1)) * (.8 + .35 * t)[..., None] + (f * .05)[..., None]
    save('palm_bark', c, blur(h + f * .08, 1.2), .92 + f * .02, 4.5)
def bark():
    w = noise(181, 3, 90, 1.6, ax=1, ay=.16); a = np.abs(w); f = noise(182, 40, 512, .7); c = mix(col('453a30'), col('8d7d69'), sm(.05, .9, a)) + (f * .035)[..., None]; save('bark', c, blur(sm(0, .9, a) + f * .06, .8), .93 + f * .02, 3.6)
def zellige():
    n = 6; X, Y = (U * n) % 1 - .5, (W_ * n) % 1 - .5; ang = np.arctan2(Y, X); r = np.hypot(X, Y); star = lambda k, a, b: r < (a + b * np.abs(((ang * k / 6.283) % 1) - .5) * 2)
    c = fill('e9e2d0'); c = np.where((r < .47)[..., None], col('2f6f86'), c); c = np.where(star(8, .24, .17)[..., None], col('efe6d2'), c); c = np.where(star(8, .13, .11)[..., None], col('c58a3a'), c); c = np.where((r < .09)[..., None], col('27566d'), c); corner = np.hypot(np.abs(X) - .5, np.abs(Y) - .5) < .16; c = np.where(corner[..., None], col('b4552f'), c)
    c = np.stack([blur(c[..., k].astype(np.float32), .8) for k in range(3)], -1); i, d, _, _ = bricks(n, n, off=0, gap=.02, rnd=.01); e = sm(0, .02, d); t = rnd_id(i, 5); f = noise(191, 2, 60, 1.6); c = c * (.88 + .16 * t)[..., None] * (1 + f * .03)[..., None]; c = mix(col('a89c86'), c, e)
    save('zellige', c, blur(e * .8 + f * .06, .8), .22 + (1 - e) * .6 + np.abs(f) * .05, 1.6)
def plain():
    f = noise(201, 60, 512, .5); b = noise(202, 1, 12, 2.2); save('plain', fill('e6e6e4') + (f * .006 + b * .012)[..., None], f * .02, .60 + b * .03, .8)
def hedge():
    leaf = np.asarray(Image.open(f'{ROOT}/models/tree/blatt1.bmp').convert('RGB')).astype(np.float32) / 255; P = 80; M = N + 2 * P; r = rs(210); img = np.zeros((M, M, 3), np.float32); img[:] = col('10160a'); hh = np.zeros((M, M), np.float32); mask = (leaf.min(2) < .72).astype(np.float32); n = 5200
    for k in range(n):
        x, y = r.rand(2) * N; z = k / n; s = r.uniform(.11, .20); a = r.rand() * 360; Mx = cv2.getRotationMatrix2D((128, 256), a, s); 
        R = 56; Mx[:, 2] += [R - 128, R - 256]; l = cv2.warpAffine(leaf, Mx, (2 * R, 2 * R), flags=cv2.INTER_AREA); m = cv2.warpAffine(mask, Mx, (2 * R, 2 * R)); tone = (.30 + 1.0 * z) * r.uniform(.7, 1.0) * np.array([r.uniform(.62, .85), .92, .8])
        for ox in ((0, N) if x < P else (0, -N) if x > N - P else (0,)):
            for oy in ((0, N) if y < P else (0, -N) if y > N - P else (0,)):
                X0, Y0 = int(x + ox + P - R), int(y + oy + P - R)
                if X0 < 0 or Y0 < 0 or X0 + 2 * R > M or Y0 + 2 * R > M: continue
                s_ = (slice(Y0, Y0 + 2 * R), slice(X0, X0 + 2 * R)); img[s_] = img[s_] * (1 - m[..., None]) + l * tone * m[..., None]; hh[s_] = hh[s_] * (1 - m) + (z + l.mean(2) * .1) * m
    save('hedge', img[P:-P, P:-P], blur(hh[P:-P, P:-P], .7), .62 + 0 * U, 2.0)
def sand():
    # wind ripples, footprints-softened dimples, shell grit
    w = noise(701, 1, 7) * .012; t = (W_ + w) * 22; rip = (np.sin(t * 2 * np.pi) * .5 + .5) ** 1.4 * sm(.35, .7, n01(702, 2, 6)); g = noise(703, 90, N / 2, .4); soft = noise(704, 3, 30, 2.2); a, b, ids = worley(705, 260, .01); dim = sm(.42, .1, a) * (rnd_id(ids, 706) > .62)
    c = mix(col('c9ab7c'), col('e3cda2'), n01(707, 2, 60)) * (1 + g[..., None] * .045); grit = noise(708, 200, N / 2, 0); c = mix(c, col('8d7350'), (grit > 2.6) * .55); c = mix(c, col('f6ecd8'), (grit < -2.75) * .8)
    save('sand', c * (1 - dim[..., None] * .07) * (.96 + .08 * rip[..., None]), rip * .22 + soft * .22 - dim * .4 + g * .06, .93 + g * .02, 2.6)
JOBS = dict(sand=sand, asphalt=lambda: asphalt(0), asphalt_worn=lambda: asphalt(1), paving=paving, setts=setts, herringbone=herringbone, concrete=concrete, plaster=plaster, plaster_old=plaster_old, ashlar=ashlar, rubble=rubble, planks=lambda: planks(0), planks_blue=lambda: planks(1), timber=timber, roof=roof, brick=brick, shutter=shutter, metal=metal, grass=grass, dirt_grass=dirt_grass, gravel=gravel, travertine=travertine, fabric=fabric, palm_bark=palm_bark, bark=bark, zellige=zellige, plain=plain, hedge=hedge)
for k, f in JOBS.items():
    if not ONLY or k in ONLY: f()
