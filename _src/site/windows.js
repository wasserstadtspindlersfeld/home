// The windows on the home page come alive. Behind every window is a film of four seconds that starts and ends with the
// still picture (assets/film/windows, made by _src/front/films.py). It plays when somebody scrolls the window into view,
// and again and again while the mouse, a finger or the keyboard is on it. While somebody moves about the page, a
// neighbour here and there does something too; when they stop to read, the house grows quiet. With reduced motion
// nothing moves, and to save data only a touch does it.
import { suffix } from './film.js';
const html = document.documentElement;
const calm = matchMedia('(prefers-reduced-motion: reduce)'), dark = matchMedia('(prefers-color-scheme: dark)');
const night = () => html.dataset.theme === 'dark' || (html.dataset.theme !== 'light' && dark.matches);
const AWAKE = 9000; // how long the house stays lively after somebody has moved, in ms

export function startWindows() {
  const wall = document.querySelector('.front-wall[data-films]');
  if (!wall || !suffix || !('IntersectionObserver' in window)) return;
  const all = [...wall.querySelectorAll('.window[data-film]')].map((el) => ({ el, room: el.querySelector('.window-room'), seen: false, held: false, on: false, last: 0, film: null, name: '' }));
  const of = new Map(all.map((w) => [w.el, w]));
  const thrifty = navigator.connection?.saveData;
  let line = [], moved = 0, timer = 0;

  function load(w) {
    const name = `${w.el.dataset.film}-${night() ? 'night' : 'day'}`;
    if (w.film && w.name === name) return w.film;
    drop(w);
    const film = document.createElement('video');
    film.className = 'window-film';
    film.muted = film.playsInline = film.disableRemotePlayback = true;
    for (const a of ['muted', 'playsinline']) film.setAttribute(a, '');
    film.setAttribute('aria-hidden', 'true');
    film.tabIndex = -1;
    film.preload = 'auto';
    film.src = `${wall.dataset.films}windows/${name}${suffix}`;
    film.addEventListener('ended', () => { if (w.held) play(w); else rest(w); });
    w.room.append(film);
    if (html.dataset.season === 'winter') { // the snow on the sill lies in front
      const snow = new Image();
      snow.className = 'window-snow';
      snow.alt = '';
      snow.src = `${wall.dataset.pictures}snow-${name}.webp`;
      w.room.append(snow);
      w.snow = snow;
    }
    w.name = name;
    w.film = film;
    return film;
  }
  function drop(w) {
    w.film?.remove();
    w.snow?.remove();
    w.film = w.snow = null;
    w.on = false;
  }
  function rest(w) { // the film stays: its last picture looks like the still one
    w.on = false;
    w.last = performance.now();
  }
  function stop(w) { // out of sight in the middle of the film
    w.film.pause();
    w.film.currentTime = 0;
    rest(w);
  }
  function play(w) {
    const film = load(w);
    if (w.on && !film.ended) return;
    w.on = true;
    w.last = performance.now();
    if (film.currentTime) film.currentTime = 0;
    film.play().then(() => {
      if (w.film !== film) return;
      if (film.requestVideoFrameCallback) film.requestVideoFrameCallback(() => film.classList.add('is-on')); else film.classList.add('is-on');
    }).catch(() => { if (w.film === film) w.on = false; }); // a phone that saves power says no: then it stays a picture
  }

  // Whoever comes into view gets their turn, one shortly after the other
  function next() {
    timer = 0;
    if (document.hidden || calm.matches) { line = []; return; }
    const now = performance.now(), busy = all.filter((w) => w.on).length, most = window.innerWidth < 700 ? 2 : 3;
    line = line.filter((w) => w.seen && !w.on);
    if (busy < most) {
      if (line.length) play(line.shift());
      else if (now - moved < AWAKE && busy < 2) {
        const idle = all.filter((w) => w.seen && !w.on && now - w.last > 4500);
        if (idle.length) play(idle[Math.floor(Math.random() * idle.length)]);
      }
    }
    if (line.length || (now - moved < AWAKE && all.some((w) => w.seen))) timer = setTimeout(next, line.length ? 420 : 1600);
  }
  const wake = () => { if (!timer) timer = setTimeout(next, 120); };

  if (!thrifty) {
    const near = new IntersectionObserver((list) => { for (const e of list) if (e.isIntersecting && !calm.matches) { load(of.get(e.target)); near.unobserve(e.target); } }, { rootMargin: '320px 0px' });
    const view = new IntersectionObserver((list) => {
      for (const e of list) {
        const w = of.get(e.target), seen = e.intersectionRatio >= 0.6;
        if (seen && !w.seen) line.push(w);
        w.seen = seen;
        if (!e.isIntersecting && w.on) stop(w);
      }
      if (line.length) wake();
    }, { threshold: [0, 0.6] });
    for (const w of all) { near.observe(w.el); view.observe(w.el); }
    for (const type of ['scroll', 'pointermove']) window.addEventListener(type, () => { moved = performance.now(); if (all.some((w) => w.seen)) wake(); }, { passive: true });
  }
  const hold = (w, on) => { w.held = on; if (on && !calm.matches) play(w); };
  for (const w of all) {
    w.el.addEventListener('pointerenter', () => hold(w, true));
    w.el.addEventListener('pointerleave', () => hold(w, false));
    w.el.addEventListener('pointercancel', () => hold(w, false));
    w.el.addEventListener('focus', () => { if (w.el.matches(':focus-visible')) hold(w, true); });
    w.el.addEventListener('blur', () => hold(w, false));
  }

  // light or dark: another film
  const change = () => { for (const w of all) if (w.film && w.name !== `${w.el.dataset.film}-${night() ? 'night' : 'day'}`) { drop(w); if (w.held) hold(w, true); else if (w.seen && !thrifty && !calm.matches) load(w); } };
  new MutationObserver(change).observe(html, { attributes: true, attributeFilter: ['data-theme'] });
  dark.addEventListener('change', change);
  calm.addEventListener('change', () => { if (calm.matches) all.forEach(drop); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) all.forEach((w) => { if (w.on) stop(w); }); });
}
