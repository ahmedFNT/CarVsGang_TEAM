// Loading screens: full-screen pictures shown one after the other, in a fixed order.
// The start-up load steps through them; after that every load shows the next one.
// The final chapter always shows its own picture.
const ORDER = ['load1', 'load2', 'load3', 'load4', 'load5', 'load6'], FINAL = 'load-final';
const url = (n) => `./assets/ui/${n}.webp`, wait = (ms) => new Promise((r) => setTimeout(r, ms));

export function createLoadScreen($) {
  const box = $('load'), bar = $('lpb'); let i = 0, layer = 0, active = false;
  const fetchImage = async (n) => { const im = new Image(); im.src = url(n); await im.decode(); return im.src; };
  async function show(n) {
    try { const src = await fetchImage(n), on = $(`ls${layer}`), off = $(`ls${1 - layer}`); on.src = src; on.dataset.name = n; on.classList.add('on'); off.classList.remove('on'); layer = 1 - layer; } catch (e) { console.warn(`loading picture ${n}`, e.message); }
    fetchImage(ORDER[i % ORDER.length]).catch(() => {}); // have the next one ready
  }
  const next = () => show(ORDER[i++ % ORDER.length]);
  const clear = () => { for (const k of [0, 1]) $(`ls${k}`).classList.remove('on'); };

  /** Hide the start-up screen. */
  async function hide() { box.classList.add('out'); await wait(500); if (active) return; box.hidden = true; clear(); fetchImage(FINAL).catch(() => {}); }

  /** Cover the game with the next picture, run `work` behind it, then fade out. A click or Enter ends the wait early. */
  async function cover({ text = 'Loading', final = false, ms = 3400, work }) {
    active = true; $('lt').textContent = text; bar.style.transition = 'none'; bar.style.transform = 'scaleX(0)'; clear(); box.hidden = false; box.classList.remove('out');
    await (final ? show(FINAL) : next()); void bar.offsetWidth; bar.style.transition = `transform ${ms}ms linear`; bar.style.transform = 'scaleX(1)';
    let skip; const pressed = new Promise((r) => { skip = (e) => { if (e.type === 'pointerdown' || e.code === 'Enter' || e.code === 'Space') r(); }; addEventListener('keydown', skip); box.addEventListener('pointerdown', skip); });
    await wait(500); await Promise.race([wait(ms - 500), pressed]); removeEventListener('keydown', skip); box.removeEventListener('pointerdown', skip);
    active = false; try { await work?.(); } finally { hide(); }
  }
  return { next, hide, cover, get active() { return active; } };
}
