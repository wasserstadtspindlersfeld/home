// What moves in each season: snow, rain or poplar fluff in the air, drops running down the photo's
// glass, light off the river, the shade of leaves, mist over the Spree.
// The season is picked in the head of every page (data-season on <html>) and nearly all of its
// look is CSS (assets/css/seasons.css). This file only adds the moving bits, as plain elements
// that CSS animates. When the phone or computer asks for reduced motion it adds nothing that only
// moves; light, shade and mist are still added, and CSS holds them still.

// Per season: pieces per 100 000 px² of a scene, how far one sways and drifts sideways (px), how
// far it turns (degrees), whether it also drifts behind the page (sky), and its looks (classes a1, a2 ... in seasons.css). A look is a distance
// from the eye: its share of the pieces, their size (px), the seconds one takes to fall through
// its scene, and how see-through it is. The last look is the one closest to the eye; the layer
// behind the whole page leaves it out, so nothing large passes behind the text.
const AIR = {
  winter: { density: 11, sway: [4, 18], drift: [-60, 20], turn: 0, looks: [
    { share: 0.58, size: [1.6, 3.2], time: [14, 26], o: [0.5, 0.9] },
    { share: 0.34, size: [3.4, 6.5], time: [8, 14], o: [0.6, 0.95] },
    { share: 0.08, size: [11, 24], time: [3.6, 6.5], o: [0.35, 0.6] },
  ] },
  // rain: a piece is a streak, its size is its length; it falls in a straight slant (seasons.css),
  // and only through the scenes, not behind the words of the page
  spring: { density: 9, sway: [0, 0], drift: [0, 0], turn: 0, sky: false, looks: [
    { share: 0.8, size: [12, 22], time: [0.75, 1.1], o: [0.22, 0.42] },
    { share: 0.2, size: [30, 46], time: [0.5, 0.7], o: [0.14, 0.24] },
  ] },
  summer: { density: 2.6, sway: [16, 44], drift: [80, 260], turn: 0, looks: [
    { share: 0.7, size: [3, 6], time: [18, 34], o: [0.5, 0.9] },
    { share: 0.3, size: [9, 18], time: [12, 22], o: [0.3, 0.55] },
  ] },
};
const between = ([a, b]) => a + Math.random() * (b - a);

function piece(air, looks) {
  const i = document.createElement('i');
  let pick = Math.random() * looks.reduce((sum, l) => sum + l.share, 0), n = 0;
  while (n < looks.length - 1 && pick > looks[n].share) pick -= looks[n++].share;
  const look = looks[n];
  const t = between(look.time);
  const turn = (Math.random() < 0.5 ? -1 : 1) * air.turn * (0.5 + Math.random());
  i.className = `a${n + 1}`;
  // a negative delay starts each piece somewhere along its way, so the air is full from the start
  i.style.cssText = `--x:${(Math.random() * 108 - 4).toFixed(1)}%;--s:${between(look.size).toFixed(1)}px;--t:${t.toFixed(1)}s;--d:${(-Math.random() * t).toFixed(1)}s;`
    + `--tw:${(2.4 + Math.random() * 3).toFixed(1)}s;--sw:${between(air.sway).toFixed(0)}px;--dx:${between(air.drift).toFixed(0)}px;--rot:${turn.toFixed(0)}deg;--o:${between(look.o).toFixed(2)}`;
  return i;
}

// Spring: the picture of the drops on the photo's glass is only fetched in spring, and only the one
// for the size of the screen (season-defs.html)
function glass() {
  document.querySelectorAll('.season-defs feImage[data-href]').forEach((img) => {
    const media = matchMedia(img.dataset.media);
    const load = () => { if (media.matches && !img.hasAttribute('href')) img.setAttribute('href', img.dataset.href); };
    load();
    media.addEventListener('change', load);
  });
}

// Spring: now and then a drop runs down the photo's glass
function runs(host) {
  const el = document.createElement('div');
  el.className = 'season-run';
  el.setAttribute('aria-hidden', 'true');
  for (let n = 0; n < 4; n++) {
    const i = document.createElement('i');
    const t = 16 + Math.random() * 10;
    i.style.cssText = `--x:${(8 + n * 22 + Math.random() * 14).toFixed(1)}%;--y:${(24 + Math.random() * 22).toFixed(1)}%;--len:${(90 + Math.random() * 110).toFixed(0)}px;`
      + `--t:${t.toFixed(1)}s;--d:${(-n * t / 4 - Math.random() * 3).toFixed(1)}s`;
    el.appendChild(i);
  }
  host.querySelector('img').after(el);
  return el;
}

// Light and shade that drift: light off the river on the brick walls and the shade of leaves on the
// tiles in summer, mist over the river in autumn. Each is two layers that CSS lets drift against
// each other, so the pattern keeps changing.
function shade(host, kind, place = (el) => host.prepend(el)) {
  const el = document.createElement('div');
  el.className = `season-shade is-${kind}`;
  el.setAttribute('aria-hidden', 'true');
  el.append(document.createElement('i'), document.createElement('i'));
  // every tile stands under a different part of the tree, and moves in its own time
  el.style.cssText = `--at:${Math.round(Math.random() * 300)}px ${Math.round(Math.random() * 300)}px;--d:${(-Math.random() * 17).toFixed(1)}s`;
  place(el);
  return el;
}

// Autumn: the shadow of a tree's branches on a wall or a group of tiles. Each piece is cut to its
// own tile (seasons.css), and is told where that tile sits in its group, so the pieces of a group
// are parts of one tree's shadow. They move together, so they also rest together: when the group
// is off the screen, not each piece on its own.
function boughs(group, hosts) {
  const pieces = hosts.map((host) => shade(host, 'bough'));
  const lay = () => {
    // the tree stands over the tiles it falls on, from the top of the first row of them
    const top = Math.min(...hosts.map((host) => (host === group ? 0 : host.offsetTop)));
    pieces.forEach((el, n) => {
      const host = hosts[n];
      // offsetLeft and offsetTop ignore transforms, so a tile sliding in doesn't move its shadow
      const ox = host === group ? 0 : host.offsetLeft, oy = host === group ? 0 : host.offsetTop - top;
      el.style.setProperty('--ox', `${ox}px`);
      el.style.setProperty('--oy', `${oy}px`);
      el.style.setProperty('--gw', `${group.offsetWidth}px`);
    });
  };
  lay();
  const fit = new ResizeObserver(lay);
  [group, ...hosts].forEach((el) => fit.observe(el));
  new IntersectionObserver(([e]) => pieces.forEach((el) => el.classList.toggle('is-off', !e.isIntersecting))).observe(group);
}

export function startSeasons() {
  const season = document.documentElement.dataset.season;
  // whatever moves rests while it is off the screen
  const watch = new IntersectionObserver((entries) => entries.forEach((e) => e.target.classList.toggle('is-off', !e.isIntersecting)));
  const photo = document.querySelector('.hero-photo');
  if (season === 'spring') glass();
  if (season === 'summer') {
    document.querySelectorAll('.door-finder, .site-footer').forEach((host) => watch.observe(shade(host, 'water')));
    document.querySelectorAll('.tile:not(.tile-map)').forEach((host) => watch.observe(shade(host, 'leaves')));
  }
  if (season === 'autumn') {
    if (photo) watch.observe(shade(photo, 'mist', (el) => photo.querySelector('img').after(el)));
    document.querySelectorAll('.door-finder, .site-footer').forEach((wall) => boughs(wall, [wall]));
    const grid = document.querySelector('.bento');
    if (grid) boughs(grid, [...grid.querySelectorAll('.tile:not(.tile-map)')]);
  }
  const air = AIR[season];
  if (!air || matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  // a scene's pieces fall its own height
  const fit = new ResizeObserver((entries) => entries.forEach(({ target }) => target.style.setProperty('--fall', `${target.clientHeight + 60}px`)));

  function layer(width, height, share, most, looks = air.looks) {
    const el = document.createElement('div');
    el.className = 'season-air';
    el.setAttribute('aria-hidden', 'true');
    const count = Math.max(3, Math.min(most, Math.round((width * height) / 100000 * air.density * share)));
    for (let n = 0; n < count; n++) el.appendChild(piece(air, looks));
    return el;
  }
  // [the scene, where its air goes, how full it is compared with the photo, the most pieces]
  [
    ['.hero-photo', (host, el) => host.querySelector('img').after(el), 1, 60],
    ['.door-finder', (host, el) => host.prepend(el), 0.9, 26],
    ['.site-footer', (host, el) => host.prepend(el), 0.5, 34],
    ['.b3d-stage', (host, el) => host.querySelector('canvas').after(el), 0.5, 40],
  ].forEach(([selector, place, share, most]) => {
    const host = document.querySelector(selector);
    if (!host) return;
    const el = layer(host.clientWidth, host.clientHeight, share, most);
    place(host, el);
    fit.observe(el);
    watch.observe(el);
  });

  if (season === 'spring' && photo) watch.observe(runs(photo));

  // and a thin one behind the whole page
  if (air.sky === false) return;
  const sky = layer(window.innerWidth, window.innerHeight, 0.25, 26, air.looks.slice(0, -1));
  sky.classList.add('is-sky');
  document.body.prepend(sky);
}
