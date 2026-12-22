// "Find a door" on the home page is a small enamel sign in the brickwork under the roof. When it is tapped it grows into
// the door search, and the wall makes room for it: the bricks beside it move out of the way, course by course, the house
// below goes down, and new bricks slide in from both sides to close the gaps. Closing is the same film backwards.
// At rest the wall is a plain background (site.css); while it moves, every brick is painted on a canvas over it, cut from
// the same picture. One clock moves the bricks, the sign and the house below, so no gap ever opens between them.
const CLOSED = 6, ABOVE = 2, BELOW = 2; // courses of bricks: as high as the small sign, and the wall above and below it
const TILE = [8, 30]; // the picture of the wall: bricks across, courses down
const END = 1080, BACK = 1.55; // ms to open, and how much faster it closes
const { abs, ceil, max, min, round } = Math;
const clamp = (x) => min(1, max(0, x));
const soft = (x) => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); }; // starts and ends gently
const land = (x) => 1 - (1 - clamp(x)) ** 3; // comes in fast, lands gently

export function startFinder(sign) {
  const wall = sign.parentNode, front = wall.parentNode, button = sign.querySelector('.finder-open'), body = sign.querySelector('.finder-body'), input = sign.querySelector('input');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  let open = false, at = 0, last = 0, running = false, stage = null;

  // the lengths, in pixels
  function measure() {
    const style = getComputedStyle(wall), get = (name) => parseFloat(style.getPropertyValue(name));
    const width = wall.clientWidth, across = 8 * get('--n'), brick = width / across, row = (brick * 0.11) / 0.3;
    const rows = ceil(body.offsetHeight / row / 2) * 2 + CLOSED; // an even number, so that the courses still alternate below
    return { width, across, brick, row, small: get('--small'), wide: get('--wide'), rows, more: rows - CLOSED };
  }
  const settle = (m) => { // the finished wall, without any script at work
    wall.classList.toggle('is-open', open);
    if (m && open) wall.style.setProperty('--rows', m.rows + ABOVE + BELOW);
  };

  // everything that moves -------------------------------------------------------------------------------
  function prepare() {
    const m = measure(), dpr = min(2, devicePixelRatio || 1), shown = open;
    open = true; // the page is laid out as it will be when open; the house below is held up until it has got there
    settle(m);
    open = shown;
    const canvas = document.createElement('canvas'), height = (m.rows + ABOVE + BELOW) * m.row;
    canvas.width = round(m.width * dpr);
    canvas.height = ceil(height * dpr);
    canvas.style.height = `${canvas.height / dpr}px`;
    canvas.setAttribute('aria-hidden', 'true');
    wall.prepend(canvas);
    stage = { ...m, dpr, canvas, pen: canvas.getContext('2d'), moving: [], when: timetable(m.more), gap: getComputedStyle(wall).getPropertyValue('--front-gap').trim() };
    stage.sheet = sheet();
  }
  function hold() { // take hold of what is below, as far down as can be seen
    letGo();
    const far = innerHeight + stage.more * stage.row;
    for (let from of [wall, front, front.parentNode]) while ((from = from.nextElementSibling)) {
      if ((from.localName !== 'script') && from.getBoundingClientRect().top < far) stage.moving.push(from);
    }
    stage.moving.forEach((el) => { el.style.willChange = 'transform'; });
  }
  function letGo() {
    stage.moving.forEach((el) => { el.style.willChange = el.style.transform = ''; });
    stage.moving = [];
    sign.style.width = sign.style.height = '';
  }
  function clear() { // back to the plain background
    if (!stage) return;
    letGo();
    stage.canvas.remove();
    body.style.opacity = body.style.transform = '';
    stage = null;
    settle();
  }

  // The bricks in the size of the screen. One more brick at the right end, for the courses that start with half a brick.
  let photo = null;
  function fetchPhoto() {
    const src = /url\("?([^")]+)/.exec(getComputedStyle(wall).backgroundImage)?.[1];
    if (src && photo?.src !== src) { photo = new Image(); photo.onload = () => { if (stage) stage.sheet = sheet(); }; photo.src = src; }
    return photo;
  }
  function sheet() {
    const { brick, row, dpr } = stage, c = document.createElement('canvas'), w = brick * TILE[0] * dpr, h = row * TILE[1] * dpr, p = c.getContext('2d'), im = fetchPhoto();
    c.width = ceil(w + brick * dpr * 1.5);
    c.height = ceil(h + 2);
    if (im?.complete && im.naturalWidth) for (const y of [0, h]) for (const x of [0, w]) p.drawImage(im, x, y, w, h);
    return c;
  }

  // The wall t ms after the tap
  function draw(t) {
    const { pen, sheet: s, dpr, width, across, brick, row, rows, more, small, wide, canvas } = stage;
    const B = brick * dpr, R = row * dpr, mid = (across / 2) * B, m0 = small / 2, m1 = wide / 2;
    const down = round(more * R * soft((t - 90) / 560)); // how far the house below has gone down, in whole pixels of the screen
    pen.fillStyle = stage.gap;
    pen.fillRect(0, 0, canvas.width, canvas.height);
    // one brick, or the part of it from `from` to `to`: `col` is its place in the wall (in bricks from the left), i its course
    const lay = (i, col, x, y, from = 0, to = 1) => {
      const sx = ((((col % TILE[0]) + TILE[0]) % TILE[0]) + from) * B, sy = (i % TILE[1]) * R, w = (to - from) * B;
      pen.drawImage(s, sx, sy, w + 1, R + 1, x + from * B, y, w + 1, R + 1);
    };
    const course = (i, y) => { for (let c = i % 2 ? 0 : -0.5; c < across; c++) lay(i, c, c * B, y); };
    for (let i = 0; i < ABOVE; i++) course(i, i * R);
    const side = across / 2; // bricks from the middle to the edge of the screen
    // the courses beside the small sign: the bricks further out go first, the ones behind them follow
    for (let i = ABOVE; i < ABOVE + CLOSED; i++) {
      const half = i % 2 ? 0 : 0.5, rest = side - m0, late = abs(i - ABOVE - CLOSED / 2 + 0.5) * 16;
      for (let k = -half; k < rest; k++) {
        const away = (m1 - m0) * B * soft((t - late - (1 - (k + half) / rest) * 150) / 400), from = k < 0 ? 0.5 : 0;
        lay(i, side + m0 + k, mid + (m0 + k) * B + away, i * R, from);
        lay(i, side - m0 - k - 1, mid - (m0 + k + 1) * B - away, i * R, 0, 1 - from);
      }
    }
    // new courses slide in from the sides as soon as there is room for them
    for (let n = 0; n < more; n++) {
      const i = ABOVE + CLOSED + n, start = stage.when(n + 1);
      if (t <= start) continue;
      const half = i % 2 ? 0 : 0.5, y = i * R;
      for (let k = -half; k < side - m1; k++) {
        const x = (side - m1 + 1) * B * (1 - land((t - start - (k + half) * 16) / 300)), from = k < 0 ? 0.5 : 0;
        lay(i, side + m1 + k, mid + (m1 + k) * B + x, y, from);
        lay(i, side - m1 - k - 1, mid - (m1 + k + 1) * B - x, y, 0, 1 - from);
      }
    }
    // the courses that belong to the house below
    for (let n = 0; n < BELOW; n++) { const i = ABOVE + rows + n; course(i, round((i - more) * R) + down); }
    // the house itself, and the sign
    const up = down / dpr - more * row;
    for (const el of stage.moving) el.style.transform = `translateY(${up}px)`;
    const wider = soft((t - 150) / 480);
    sign.style.width = `${(small + (wide - small) * wider) * brick}px`;
    sign.style.height = `${CLOSED * row + down / dpr}px`;
    const there = soft((t - 330) / 330);
    body.style.opacity = there;
    body.style.transform = `translateY(${(1 - there) * -10}px)`;
  }
  // when the house below has gone down n courses
  const timetable = (more) => (n) => { let a = 0, b = 1; for (let k = 0; k < 18; k++) { const c = (a + b) / 2; if (soft(c) * more < n - 0.02) a = c; else b = c; } return 90 + 560 * b; };

  function step(now) {
    running = false;
    if (!stage) return;
    const dt = min(80, now - last); // after a hiccup it goes on from where it was
    last = now;
    at = open ? min(END, at + dt) : max(0, at - dt * BACK);
    draw(at);
    if (open ? at < END : at > 0) wake();
    else if (open) letGo(); // the painted wall stays until it closes
    else clear();
  }
  function wake() {
    if (running) return;
    running = true;
    requestAnimationFrame((now) => { if (now - last > 200) last = now - 16; step(now); });
  }

  function toggle(to = !open, still = calm.matches) {
    if (to === open) return;
    open = to;
    button.setAttribute('aria-expanded', open);
    if (still) { clear(); at = open ? END : 0; settle(measure()); return; }
    if (!stage) prepare();
    hold();
    draw(at); // in the same picture as the new layout
    wake();
  }

  button.addEventListener('click', (e) => {
    toggle();
    // With a mouse or a keyboard you can type at once. On a phone the on-screen keyboard would cover the wall, so it waits for a tap.
    if (open && (e.detail === 0 || matchMedia('(pointer: fine)').matches)) input.focus({ preventScroll: true });
    if (open) {
      const over = wall.getBoundingClientRect().bottom + 24 - innerHeight;
      if (over > 0) scrollBy({ top: over, behavior: calm.matches ? 'auto' : 'smooth' });
    }
  });
  sign.addEventListener('keydown', (e) => { if (e.key === 'Escape' && open) { toggle(false); button.focus({ preventScroll: true }); } });
  // the picture of the wall is needed the moment somebody taps
  (window.requestIdleCallback || setTimeout)(fetchPhoto);
  // another width, light or season: the background takes over again
  let width = innerWidth;
  const again = () => { if (stage && open) { at = END; clear(); } if (open) settle(measure()); };
  addEventListener('resize', () => { if (innerWidth !== width) { width = innerWidth; again(); if (!open) { at = 0; clear(); } } });
  new MutationObserver(again).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'data-season'] });
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', again);
  // a longer message under the number: the sign grows by a few courses
  new ResizeObserver(() => { if (open && at === END && !running && measure().rows + ABOVE + BELOW !== +wall.style.getPropertyValue('--rows')) again(); }).observe(body);
  // coming back to the page with a number still in it, or with a mistake to show
  const restore = () => { if (input.value) toggle(true, true); };
  restore();
  addEventListener('pageshow', restore);
}
