// Small enhancements for every page. The site works without this file:
// it only reshapes the Markdown content into cards, rows and tap-to-open questions.
import { parseDoor, doorHash } from '../building-3d/door.js';
import { startSeasons } from './seasons.js';
import { startSanta } from './santa.js';
import { say } from './words.js';
import { startLanguages, arrive } from './voyage.js';
import { startWindows } from './windows.js';
import { startFinder } from './finder.js';

document.documentElement.classList.add('js');

const ICONS = {
  phone: '<path d="M6.5 3.5h3l1.5 4-2 1.3a10 10 0 0 0 6.2 6.2l1.3-2 4 1.5v3a2 2 0 0 1-2.2 2A16 16 0 0 1 4.5 5.7a2 2 0 0 1 2-2.2z"/>',
  mail: '<rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="m4 7 8 6 8-6"/>',
  external: '<path d="M14 4.5h5.5V10"/><path d="M19.5 4.5 11 13"/><path d="M18 14v4.5a1 1 0 0 1-1 1H5.5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1H10"/>',
  pin: '<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',
  calendar: '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  doc: '<path d="M13.5 3.5H7a1.5 1.5 0 0 0-1.5 1.5v14A1.5 1.5 0 0 0 7 20.5h10a1.5 1.5 0 0 0 1.5-1.5V8.5z"/><path d="M13.5 3.5v5h5M9 13h6M9 16.5h6"/>',
  chevron: '<path d="m6 9.5 6 6 6-6"/>',
  calculator: '<rect x="5" y="3.5" width="14" height="17" rx="2"/><path d="M8.5 7.5h7M8.5 12h.01M12 12h.01M15.5 12h.01M8.5 15.5h.01M12 15.5h.01M15.5 15.5h.01"/>',
};
// Motion follows the phone or computer: none at all when it asks for reduced motion
const motionOK = () => !matchMedia('(prefers-reduced-motion: reduce)').matches;
const EASE = 'cubic-bezier(0.2, 0.75, 0.25, 1)';

const icon = (name) => `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name]}</svg>`;
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };

// Menu button (phones): a full-screen sheet; the page behind it doesn't scroll
const toggle = document.querySelector('.menu-toggle');
const nav = document.getElementById('site-nav');
if (toggle && nav) {
  const setOpen = (open) => {
    toggle.setAttribute('aria-expanded', String(open));
    nav.dataset.open = String(open);
    document.documentElement.toggleAttribute('data-menu-open', open);
  };
  toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
  nav.addEventListener('click', (e) => { if (e.target.closest('a')) setOpen(false); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') { setOpen(false); toggle.focus(); } });
  matchMedia('(min-width: 1024px)').addEventListener('change', (e) => { if (e.matches) setOpen(false); });
}

// Light or dark: "system" follows the phone or computer; a light or dark choice is remembered
// on this device. The head of every page applies the saved choice before the first paint.
const root = document.documentElement;
const THEMES = ['system', 'light', 'dark'];
const savedTheme = () => { try { return localStorage.getItem('theme'); } catch { return null; } };
let themeSet = root.hasAttribute('data-theme') && THEMES.includes(savedTheme());
// The browser's own bar takes the colour of the page, which changes with light, dark and the season
function paintBar() {
  const paper = getComputedStyle(document.body).backgroundColor;
  document.querySelectorAll('meta[name="theme-color"]').forEach((m) => m.setAttribute('content', paper));
}
function setTheme(pref) {
  if (pref === 'light' || pref === 'dark') { root.dataset.theme = pref; themeSet = true; }
  else if (themeSet) { delete root.dataset.theme; themeSet = false; } // leave a theme we didn't set alone
  root.dataset.themePref = pref;
  paintBar();
  document.querySelectorAll('[data-appearance] input').forEach((i) => { i.checked = i.value === pref; });
}
setTheme(THEMES.includes(savedTheme()) ? savedTheme() : 'system');
document.querySelectorAll('[data-appearance]').forEach((group) => group.addEventListener('change', (e) => {
  const pref = e.target.value;
  try { if (pref === 'system') localStorage.removeItem('theme'); else localStorage.setItem('theme', pref); } catch { /* private mode: still switch this page */ }
  // one soft cross-fade between light and dark, where the browser can
  if (!document.startViewTransition || !motionOK()) { setTheme(pref); return; }
  root.classList.add('vt-theme');
  document.startViewTransition(() => setTheme(pref)).finished.finally(() => root.classList.remove('vt-theme'));
}));
window.addEventListener('storage', (e) => { if (e.key === 'theme') setTheme(THEMES.includes(e.newValue) ? e.newValue : 'system'); });
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', paintBar);
window.addEventListener('pageshow', (e) => { if (e.persisted) setTheme(THEMES.includes(savedTheme()) ? savedTheme() : 'system'); });

// The pop-ups in the header (language, light or dark) close after a tap outside or Escape, and the appearance
// one after a tap on a choice
document.querySelectorAll('.theme-menu, .lang-menu').forEach((menu) => {
  let byPointer = false;
  menu.addEventListener('pointerdown', () => { byPointer = true; });
  menu.addEventListener('keydown', (e) => {
    byPointer = false;
    if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); }
  });
  menu.addEventListener('change', () => { if (byPointer) menu.open = false; }); // arrow keys keep it open
  document.addEventListener('click', (e) => { if (menu.open && !menu.contains(e.target)) menu.open = false; });
  window.addEventListener('pagehide', () => { menu.open = false; });
});

// What a link in a fact row does, and how its value reads best
function actionFor(a) {
  const href = a.getAttribute('href') || '';
  if (href.startsWith('tel:')) return { label: say('call'), icon: 'phone' };
  if (href.startsWith('mailto:')) return { label: say('email'), icon: 'mail' };
  if (/\.ics($|\?)/i.test(href)) return { label: say('calendar'), icon: 'calendar' };
  if (/\.pdf($|\?)/i.test(href)) return { label: say('pdf'), icon: 'doc' };
  if (/maps\.app\.goo\.gl|google\.[a-z.]+\/maps|maps\.apple/.test(href)) return { label: say('map'), icon: 'pin' };
  return { label: say('open'), icon: 'external' };
}
function tidyValue(a) {
  const text = a.textContent.trim();
  if (/^https?:\/\//.test(text)) {
    try { return new URL(text).hostname.replace(/^www\./, ''); } catch { return text; }
  }
  return text;
}

// Markdown tables with empty headings are label/value lists: turn them into fact rows
document.querySelectorAll('.prose table').forEach((table) => {
  if (table.closest('#app')) return; // the calculator looks after its own
  const heads = [...table.querySelectorAll('thead th')];
  const headerless = heads.length > 0 && heads.every((th) => !th.textContent.trim());
  const rows = [...table.querySelectorAll('tbody tr')];
  if (headerless && rows.every((tr) => tr.children.length >= 2)) {
    const list = el('ul', 'facts panel');
    rows.forEach((tr) => {
      const cells = [...tr.children];
      const label = cells.slice(0, -1).map((c) => c.textContent.trim()).filter(Boolean).join(' · ');
      const valueCell = cells[cells.length - 1];
      const link = valueCell.querySelector('a');
      const li = document.createElement('li');
      if (link && valueCell.textContent.trim() === link.textContent.trim()) {
        const act = actionFor(link);
        const a = el('a', 'fact');
        a.href = link.href;
        if (/^https?:/.test(link.getAttribute('href'))) { a.target = '_blank'; a.rel = 'noopener'; }
        a.innerHTML = `<span class="fact-k"></span><span class="fact-v"></span><span class="fact-act">${icon(act.icon)}${act.label}</span>`;
        // a link to a file only says "Download" or its file name: its label reads better
        const text = link.textContent.trim();
        const fileLike = /\.(pdf|ics|mp4|zip)$/i.test(link.getAttribute('href'));
        a.querySelector('.fact-k').textContent = fileLike ? '' : label;
        a.querySelector('.fact-v').textContent = fileLike ? label : tidyValue(link);
        li.appendChild(a);
      } else {
        const div = el('div', 'fact', '<span class="fact-k"></span><span class="fact-v"></span>');
        div.querySelector('.fact-k').textContent = label;
        div.querySelector('.fact-v').innerHTML = valueCell.innerHTML;
        li.appendChild(div);
      }
      list.appendChild(li);
    });
    table.replaceWith(list);
    return;
  }
  // tables of figures (marked {: .figures} in the page) stay tables on phones
  const figures = table.classList.contains('figures');
  if (!figures) table.classList.add(headerless ? 'headerless' : 'data');
  if (!headerless && !figures) {
    const labels = heads.map((th) => th.textContent.trim());
    rows.forEach((tr) => [...tr.children].forEach((td, i) => { if (labels[i]) td.dataset.label = labels[i]; }));
  }
  const wrap = el('div', 'table-wrap');
  table.replaceWith(wrap);
  wrap.appendChild(table);
});

// Lists of PDF links become download rows
document.querySelectorAll('.prose ul:not(.facts)').forEach((ul) => {
  const items = [...ul.children];
  const isDocs = items.length > 0 && items.every((li) => {
    const a = li.querySelector('a');
    return a && li.children.length === 1 && li.textContent.trim() === a.textContent.trim() && /\.pdf($|\?)/i.test(a.getAttribute('href'));
  });
  if (!isDocs) return;
  ul.classList.add('docs', 'panel');
  items.forEach((li) => {
    const a = li.querySelector('a');
    a.insertAdjacentHTML('afterbegin', icon('doc'));
    a.insertAdjacentHTML('beforeend', '<span class="doc-tag">PDF</span>');
  });
});

// A list of links to sections on the same page becomes a row of chips
document.querySelectorAll('.prose ul').forEach((ul) => {
  const items = [...ul.children];
  if (items.length > 1 && items.every((li) => li.children.length === 1 && li.firstElementChild.matches('a[href^="#"]'))) ul.classList.add('jumps');
});

// The calculator link becomes a button
document.querySelectorAll('.prose a[href$="heating-costs.html"]').forEach((a) => {
  const li = a.closest('li');
  if (!li || li.textContent.trim() !== a.textContent.trim()) return; // only the one that stands on its own
  a.classList.add('cta');
  li.classList.add('cta-item');
  a.textContent = say('open_calculator');
  a.insertAdjacentHTML('afterbegin', icon('calculator'));
});

// Nearby: a heading followed by a photo becomes a place card
const prose = document.querySelector('.prose');
if (prose && prose.hasAttribute('data-places')) {
  [...prose.querySelectorAll('h3, h4')].forEach((h) => {
    const next = h.nextElementSibling;
    const photo = next && next.matches('p') && next.children.length === 1 && next.querySelector(':scope > img') ? next : null;
    if (!photo) return;
    const level = Number(h.tagName[1]);
    const card = el('article', 'place panel');
    h.before(card);
    photo.classList.add('place-img');
    card.append(photo, h);
    let n = card.nextElementSibling;
    while (n && !(/^H[1-6]$/.test(n.tagName) && Number(n.tagName[1]) <= level) && !n.classList.contains('place')) {
      const following = n.nextElementSibling;
      card.appendChild(n);
      n = following;
    }
  });
}

// FAQ: every question opens on tap; links to a question open it
if (document.querySelector('[data-accordion]')) {
  [...prose.querySelectorAll(':scope > h2')].forEach((h2) => {
    const details = el('details', 'qa panel');
    const summary = document.createElement('summary');
    const body = el('div', 'qa-body');
    h2.before(details);
    let n = h2.nextElementSibling;
    while (n && n.tagName !== 'H2') { const following = n.nextElementSibling; body.appendChild(n); n = following; }
    summary.appendChild(h2);
    summary.insertAdjacentHTML('beforeend', icon('chevron'));
    details.append(summary, body);
  });
  // answers unfold and fold instead of jumping open and shut
  if (motionOK()) {
    prose.querySelectorAll('details.qa').forEach((d) => {
      const summary = d.querySelector('summary');
      const body = d.querySelector('.qa-body');
      let anim = null;
      summary.addEventListener('click', (e) => {
        e.preventDefault();
        const from = d.offsetHeight;
        if (anim) anim.cancel();
        if (d.open && !d.classList.contains('is-closing')) {
          d.classList.add('is-closing');
          const to = summary.offsetHeight + (d.offsetHeight - d.clientHeight); // keeps the border
          anim = d.animate({ height: [`${from}px`, `${to}px`] }, { duration: 260, easing: EASE });
          anim.onfinish = () => { d.open = false; d.classList.remove('is-closing'); anim = null; };
        } else {
          d.classList.remove('is-closing');
          d.open = true;
          anim = d.animate({ height: [`${from}px`, `${d.offsetHeight}px`] }, { duration: 340, easing: EASE });
          body.animate({ opacity: [0, 1], transform: ['translateY(-6px)', 'none'] }, { duration: 340, easing: EASE });
          anim.onfinish = () => { anim = null; };
        }
      });
    });
  }
  const openFromHash = () => {
    const target = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    const details = target && target.closest('details');
    if (details) { details.open = true; target.scrollIntoView({ block: 'start' }); }
  };
  openFromHash();
  window.addEventListener('hashchange', openFromHash);
}

// "On this page" links for longer pages
const toc = document.querySelector('[data-toc]');
if (toc) {
  const heads = [...document.querySelectorAll('.prose h2[id]')];
  if (heads.length >= 3) {
    const list = document.createElement('ul');
    heads.forEach((h) => {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = `#${h.id}`;
      a.textContent = h.textContent;
      li.appendChild(a);
      list.appendChild(li);
    });
    toc.appendChild(list);
    toc.hidden = false;
  }
}

// "Find a door" on the home page sends you to the 3D map. The sign it opens from is in the brickwork (finder.js).
const finder = document.querySelector('.door-finder');
if (finder) {
  startFinder(finder);
  const input = finder.querySelector('input');
  const help = finder.querySelector('.finder-help');
  const original = help.innerHTML;
  finder.addEventListener('submit', (e) => {
    e.preventDefault();
    const r = parseDoor(input.value);
    if (r.error) {
      help.textContent = r.error;
      finder.classList.add('has-error');
      input.focus();
      return;
    }
    location.href = `${finder.getAttribute('action')}#${doorHash(r)}`;
  });
  input.addEventListener('input', () => {
    if (!finder.classList.contains('has-error')) return;
    finder.classList.remove('has-error');
    help.innerHTML = original;
  });
}

// The building in the snow globe is only fetched when somebody comes near it (globe.js)
const globe = document.querySelector('.globe');
if (globe && 'IntersectionObserver' in window) {
  new IntersectionObserver((entries, watch) => {
    if (!entries.some((e) => e.isIntersecting)) return;
    watch.disconnect();
    import(globe.dataset.globe).then(({ startGlobe }) => startGlobe(globe, globe.parentNode.nextElementSibling, finder?.querySelector('input'))).catch(() => {}); // the still picture stays
  }, { rootMargin: '500px' }).observe(globe);
}

// Snow, rain, light and shade, depending on the season
startSeasons();
startSanta();
startLanguages();
startWindows();
arrive();
