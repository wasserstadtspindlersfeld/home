// The snow globe on the home page: a small model of the building that you can turn and shake.
// The building is a real 3D model (made by _src/front/globe_model.py, drawn by globe-model.js), painted anew for
// every picture the screen shows while it turns, so it moves as smoothly as the screen can. Where that does not
// work (no WebGL 2), the still picture stays. The snow falls between the building and the glass.
// Typing a door number in the door search turns the building until that wing is in front, and names it.
import { parseDoor } from '../building-3d/door.js';
import { say } from './words.js';
import { createPainter, loadModel, loadLight } from './globe-model.js';

const BASE = 0.62; // how far the building is turned in the still picture (radians)
const TURN = 0.42; // degrees per pixel you drag
// Where each wing is on the floor plan (_src/building-3d/geometry.js), and the middle of the plan
const WINGS = { 1: [151, 354], 2: [217, 360], 3: [313, 355], 4: [476, 357], 5: [312, 498], 6: [475, 562], 7: [396, 636], 8: [228, 636], 9: [150, 638] };
const CENTRE = [313.5, 497], METRES = 98, FLAKES = 380;
const { abs, atan2, cos, sin, exp, hypot, PI, min, max, round, random, sqrt } = Math;

export function startGlobe(globe, button, input) {
  const view = globe.querySelector('.globe-view'), house = globe.querySelector('.globe-house'), pin = globe.querySelector('.globe-pin'), link = globe.closest('a');
  const { pictures } = globe.dataset, wings = JSON.parse(globe.dataset.wings), entrances = JSON.parse(globe.dataset.entrances);
  const page = document.documentElement, dusk = matchMedia('(prefers-color-scheme: dark)'), calm = matchMedia('(prefers-reduced-motion: reduce)');
  const canvas = document.createElement('canvas'), falling = new Float32Array(FLAKES * 3);
  canvas.setAttribute('aria-hidden', 'true');
  const painter = createPainter(canvas, falling);
  if (painter) house.append(canvas);

  // the model, and its light for the day or the night ---------------------------------------------------
  const version = new URL(import.meta.url).search, files = {};
  const file = (name, load) => (files[name] ||= load(`${pictures}${name}.bin${version}`).catch((e) => { delete files[name]; throw e; }));
  const mode = () => ((page.dataset.theme || (dusk.matches ? 'dark' : 'light')) === 'dark' ? 'night' : 'day');
  async function light() {
    if (!painter) return;
    const now = mode(), model = await file('model', loadModel), bytes = await file(`light-${now}`, (url) => loadLight(url, model));
    if (now !== mode()) return; // changed again in the meantime
    const first = !painter.ready;
    if (!painter.lost) painter.give(model, now, bytes);
    if (first && marked) face();
    else if (first && !calm.matches) { angle = seen ? -360 : -150; go(0); } // the first time it turns into view (once around if the still picture has been seen already)
    stale = true;
    wake();
  }

  // degrees, and degrees per millisecond. `goal` is where it wants to go, `hand` where the finger has put it.
  let angle = 0, speed = 0, goal = null, haste = 0, hand = 0;
  let held = null, storm = 0, marked = null, stale = true, px = 0, seen = false, last = 0, running = false;

  function size() {
    px = view.clientWidth;
    painter?.size(round(px * min(2, devicePixelRatio || 1)));
    stale = true;
    wake();
  }

  // the camera of the pictures: 13.5 away, 7.4 up, looking at a point 1.3 above the ground
  function onScreen(x, y, z) {
    const t = (angle * PI) / 180 + BASE, wx = x * cos(t) - y * sin(t), wy = x * sin(t) + y * cos(t);
    const far = hypot(13.5, 6.1), fy = 13.5 / far, fz = -6.1 / far, dy = wy + 13.5, dz = z - 7.4;
    const depth = dy * fy + dz * fz, up = dz * fy - dy * fz, k = 84 / 36 / depth;
    return [(0.5 + wx * k) * px, (0.5 - up * k) * px];
  }
  let broad = 0;
  function drawPin() {
    pin.hidden = !marked;
    if (pin.hidden) return;
    broad ||= pin.offsetWidth / 2;
    const [x, y] = onScreen((marked[0] - CENTRE[0]) / METRES, (CENTRE[1] - marked[1]) / METRES, 0.82);
    const cx = max(broad, min(px - broad, x)); // the label stays inside, its tip stays on the wing
    pin.style.setProperty('--off', `${(cx - x).toFixed(2)}px`);
    pin.style.transform = `translate(${(cx - broad).toFixed(2)}px, ${y.toFixed(2)}px) translateY(calc(-100% - 12px))`;
  }

  // the snow: flakes in a ball of water. Places are in units of the ball's radius, from its middle. Each flake
  // falls at its own depth, so it lands further back or further to the front on the round ground.
  const ground = (x, depth) => 0.37 + 0.43 * depth * sqrt(max(0, 1 - (x / 0.93) ** 2));
  const flakes = Array.from({ length: FLAKES }, () => {
    let x, y; // anywhere in the air
    const depth = random() * 2 - 1;
    do { x = random() * 2 - 1; y = random() * 2 - 1; } while (hypot(x, y) > 1 || y > ground(x, depth));
    return { x, y, depth, size: 0.6 + random() * 1.5, vx: 0, vy: 0, sway: random() * 6 };
  });
  function fall(dt) {
    let n = 0;
    for (const f of flakes) {
      if (dt) {
        f.sway += dt * 0.002;
        const slow = 0.985 ** (dt / 16), sink = 0.00005 + f.size * 0.00003;
        f.vx = (f.vx + (random() - 0.5) * storm * 0.00042) * slow;
        f.vy = (f.vy + (random() - 0.56) * storm * 0.00042) * slow + sink * (1 - slow);
        f.x += f.vx * dt + sin(f.sway) * 0.00002 * dt;
        f.y += f.vy * dt;
        const out = hypot(f.x, f.y);
        if (out > 1) { f.x /= out; f.y /= out; f.vx *= -0.4; f.vy *= -0.4; }
        if (f.y > ground(f.x, f.depth)) {
          if (storm > 0.2) { f.y = ground(f.x, f.depth); f.vy = -abs(f.vy) * 0.5; } // still stirred up
          else { f.x = (random() * 2 - 1) * 0.95; f.y = -sqrt(1 - f.x * f.x); f.vx = 0; f.vy = sink; } // landed: another one starts at the top
        }
      }
      if (f.y > ground(f.x, f.depth)) continue;
      falling[n * 3] = 0.5 + f.x * 0.44; falling[n * 3 + 1] = 0.545 + f.y * 0.44; falling[n * 3 + 2] = f.size;
      n++;
    }
    storm = storm < 0.02 ? 0 : storm * 0.9982 ** dt;
    return n;
  }

  // one step -----------------------------------------------------------------------------------------
  // Everything goes by the clock, not by the picture: the same movement on a screen with 60 and with 120 pictures a second.
  function move(dt) {
    if (held !== null) {
      const from = angle;
      angle += (hand - angle) * (1 - exp(-dt / 30)); // evens out a finger that reports in fits and starts
      speed += ((angle - from) / dt - speed) * (1 - exp(-dt / 40));
    } else if (goal !== null) { // a soft spring: starts gently, slows down gently, never swings past
      const off = angle - goal, c = (speed + haste * off) * dt, e = exp(-haste * dt);
      angle = goal + (off + c) * e;
      speed = (speed - haste * c) * e;
      if (abs(angle - goal) < 0.01 && abs(speed) < 0.0002) { angle = goal; goal = null; speed = 0; }
    } else if (speed) { // let go: it rolls on and comes to rest wherever it likes
      const e = exp(-dt / 650);
      angle += speed * 650 * (1 - e);
      speed = abs(speed * e) < 0.0003 ? 0 : speed * e;
    }
  }
  function go(to) {
    if (calm.matches) { angle = to; speed = 0; goal = null; stale = true; return; }
    goal = to;
    haste = max(0.0013, min(0.0042, 0.46 / max(1, abs(to - angle)))); // a long way takes longer, never a race
  }
  function step(now) {
    running = false;
    const gap = now - last, dt = max(1, min(50, gap)), before = angle;
    last = now;
    move(dt);
    const turned = angle !== before;
    if (painter && !painter.lost) {
      if (painter.ready && (turned || stale || (fine < 1 && !sharp))) {
        keepUp(turned ? gap : 0);
        sharp = !turned; // at rest it is always painted in full
        painter.paint((angle * PI) / 180 + BASE, turned ? fine : 1);
        house.classList.add('is-live');
      }
      painter.show(fall(calm.matches && !storm ? 0 : dt));
    }
    if (turned || stale) drawPin();
    stale = false;
    if ((painter && !calm.matches) || storm || goal !== null || held !== null || speed) wake();
  }
  function wake() {
    if (running || !seen) return;
    running = true;
    requestAnimationFrame((now) => { if (now - last > 200) last = now - 16; step(now); });
  }
  // On a slow phone or computer the turning building gets a little less fine, until it keeps up with the screen
  let fine = 1, sharp = true, pace = 0, count = 0;
  function keepUp(gap) {
    if (!gap || gap > 180) { count = 0; return; }
    pace = count++ ? pace + (gap - pace) * 0.15 : gap;
    if (count > 12 && pace > 19.5 && fine > 0.45) { fine *= 0.8; count = 0; }
  }

  // turning ------------------------------------------------------------------------------------------
  // The globe is a window like the others: a tap opens the map. Only pulling it sideways turns it.
  let pulled = 0;
  view.addEventListener('pointerdown', (e) => {
    pulled = 0;
    if (e.button || !painter?.ready) return;
    held = e.clientX; hand = angle; goal = null; speed = 0;
    view.setPointerCapture(e.pointerId);
    wake();
  });
  view.addEventListener('pointermove', (e) => {
    if (held === null) return;
    const by = (e.clientX - held) * TURN;
    held = e.clientX;
    pulled += abs(by) / TURN;
    hand += by;
    if (calm.matches) angle = hand;
    else if (abs(by) > 6) storm = min(2.5, storm + abs(by) * 0.02); // a quick turn stirs up the snow
    stale = true;
    wake();
  });
  const drop = () => {
    if (held === null) return;
    held = null;
    speed = calm.matches || abs(speed) < 0.004 ? 0 : max(-0.5, min(0.5, speed));
    wake();
  };
  view.addEventListener('pointerup', drop);
  view.addEventListener('pointercancel', drop);
  link.addEventListener('click', (e) => { if (pulled > 6) e.preventDefault(); pulled = 0; });
  link.addEventListener('dragstart', (e) => e.preventDefault());
  globe.classList.toggle('can-turn', !!painter);

  // shaking: the button, or (where the phone allows it without asking) the phone itself ----------------
  function shake() {
    storm = 5;
    if (!calm.matches) {
      view.classList.remove('is-shaken');
      void view.offsetWidth;
      view.classList.add('is-shaken');
    }
    wake();
  }
  button.hidden = !painter;
  button.addEventListener('click', shake);
  view.addEventListener('animationend', () => view.classList.remove('is-shaken'));
  if ('DeviceMotionEvent' in window && typeof DeviceMotionEvent.requestPermission !== 'function') {
    let quiet = 0;
    addEventListener('devicemotion', ({ acceleration: g, timeStamp }) => {
      if (!seen || calm.matches || !g || timeStamp < quiet || hypot(g.x || 0, g.y || 0, g.z || 0) < 16) return;
      quiet = timeStamp + 900;
      shake();
    });
  }

  // turn the wing that was asked for to the front, the shorter way around
  function face() {
    const [u, v] = marked, towards = (atan2(CENTRE[1] - v, u - CENTRE[0]) * 180) / PI, want = -90 - towards - (BASE * 180) / PI + (marked === WINGS[5] ? 40 : 0);
    go(angle + ((((want - angle) % 360) + 540) % 360) - 180);
  }

  // looking for a door ---------------------------------------------------------------------------------
  function find() {
    const door = input.value.trim() ? parseDoor(input.value) : { error: true };
    const before = marked;
    marked = door.error ? null : WINGS[door.wing];
    stale = true;
    if (marked) {
      const w = wings.find((o) => o.n === door.wing), has = (o) => (o.doors || []).some((d) => d.wing === door.wing && d.door === door.door);
      const entrance = entrances.find(has) || entrances.find((o) => o.wings.includes(door.wing));
      pin.textContent = `${say('wing')} ${door.wing}${entrance ? ` · ${entrance.label}` : ''}`;
      pin.style.setProperty('--dye', w.color);
      pin.style.setProperty('--dye-ink', w.ink);
      broad = 0;
      if (painter?.ready) face();
      if (!before) show();
    }
    wake();
  }
  // The first number: if the globe is below the screen (or behind the phone's keyboard), the page goes down to it a little,
  // as far as the number stays in view
  function show() {
    const space = window.visualViewport?.height ?? innerHeight, r = view.getBoundingClientRect(), over = r.top + r.height * 0.78 - space, most = input.getBoundingClientRect().top - 84;
    if (over > 0 && most > 0) scrollBy({ top: min(over, most), behavior: calm.matches ? 'auto' : 'smooth' });
  }
  if (input) { input.addEventListener('input', find); if (input.value) find(); }

  // day and night, and resting while off the screen -----------------------------------------------------
  const relight = () => light().catch(() => {}); // without the files the still picture stays
  dusk.addEventListener('change', relight);
  new MutationObserver(relight).observe(page, { attributes: true, attributeFilter: ['data-theme'] });
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; wake(); }).observe(view);
  new ResizeObserver(size).observe(view);
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); house.classList.remove('is-live'); });
  canvas.addEventListener('webglcontextrestored', () => { painter.rebuild(); relight(); });
  relight();
}
