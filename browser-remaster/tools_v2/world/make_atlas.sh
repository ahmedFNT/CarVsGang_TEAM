#!/bin/sh
# Usage: make_atlas.sh DIR_WITH_PUPPETEER_CORE   (draws tools/world/atlas.html in Chrome, writes assets/world/{atlas,leaf,ads}.webp)
cd "$(dirname "$0")/../.." || exit 1; R=$PWD; python3 -m http.server 8391 --bind 127.0.0.1 >/dev/null 2>&1 & S=$!; sleep 1
cat > "$1/atlas_run.mjs" <<J
import pp from 'puppeteer-core'; import fs from 'fs';
const b=await pp.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']}),p=await b.newPage();p.on('pageerror',e=>console.log(e.message));
await p.goto('http://127.0.0.1:8391/tools/world/atlas.html');await p.waitForFunction('window.done',{timeout:60000});
for(const i of ['a','l','d']){const u=await p.evaluate(i=>document.getElementById(i).toDataURL('image/png'),i);fs.writeFileSync(process.argv[2]+'/'+i+'.png',Buffer.from(u.split(',')[1],'base64'))}await b.close();
J
(cd "$1" && node atlas_run.mjs "$1"); kill $S
python3 - "$1" "$R/assets/world" <<'P'
import sys, numpy as np, cv2; from PIL import Image
for i, o in (('a', 'atlas'), ('l', 'leaf'), ('d', 'ads')):
    if o == 'ads': Image.open(f'{sys.argv[1]}/{i}.png').convert('RGB').save(f'{sys.argv[2]}/ads.webp', quality=78, method=5); continue
    a = np.asarray(Image.open(f'{sys.argv[1]}/{i}.png').convert('RGBA')).astype(np.float32); al = a[..., 3:] / 255; c, w = a[..., :3] * al, al.copy(); out, ow = c.copy(), w.copy()
    for s in (2, 6, 20, 60):   # bleed colour outwards under transparent texels
        b = cv2.GaussianBlur(c, (0, 0), s); bw = cv2.GaussianBlur(w, (0, 0), s)[..., None]; k = 1 - np.clip(ow, 0, 1); out += b / np.maximum(bw, 1e-4) * k * (bw > 1e-3); ow = np.maximum(ow, (bw > 1e-3) * 1.0)
    r = np.dstack([out / np.maximum(ow, 1e-3), a[..., 3]]).clip(0, 255).astype(np.uint8); Image.fromarray(r).save(f'{sys.argv[2]}/{o}.webp', quality=80, method=5, exact=True)
P
