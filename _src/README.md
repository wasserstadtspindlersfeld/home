# Source for the site's JavaScript

GitHub Pages serves the files in `assets/js/` as they are, so the site needs no build step.
Only edit this folder if you want to change how the 3D map or the menu behaves, then rebuild:

```bash
npm install
npm run build
```

- `building-3d/geometry.js`: the shape of the building (traced from `maps/resources/entrances_and_wings_colored.pdf`), the storeys and the street entrances
- `building-3d/textures.js`: the facades, roofs and ground map, drawn in code
- `building-3d/main.js`: the 3D view, the "Find a door" box and the wing buttons
- `building-3d/door.js`: reads door numbers like `1.2.3` (wing.floor.door)
- `site/site.js`: the menu button, tables and where the door search of the home page leads
- `site/seasons.js`: what moves in each season (snow, rain and fluff in the air, drops on the photo's glass, light and shade that drift)
- `site/finder.js`: the "Find a door" sign in the brickwork of the home page, and the bricks that make room for it
- `site/globe.js`: the snow globe on the home page, that turns and can be shaken (`site/globe-model.js` draws the building in it); built into `assets/js/globe.js`, which is fetched when somebody comes near it
- `site/windows.js`: plays the films behind the windows of the house front; `site/film.js` picks the right file and shows films with a see-through background
- `site/voyage.js`: the change from one language to another (see "The languages")
- `site/words.js`: hands the words of the page's language to the scripts
- `site/santa.js`, `santa/`: the Santa who flies out of the Christmas photo, until 1 January 2027 (see below)

What the map says (wings, floors, places) is in `_data/i18n/`, the entrances and wing colours are in
`_data/building.yml`, so both can be changed without touching any code.

## The languages

English pages are at the top of the site, every other language has a folder with the same pages: `de/`, `tr/`, `uk/`,
`ar/`, `pl/`, `ru/`, `vi/`, `hi/`, `es/`. Everything around the pages is in `_data/`:

- `languages.yml`: the list of languages, in the order of the language menu
- `i18n/<code>.yml`: the menu, the buttons, the home page, the 3D map
- `calculator/<code>.yml`: the bill calculator
- `statement.yml`: the German names on the yearly statement, shown next to the translation

If a page changes, change it in every language. This shows what a language is missing compared with English (texts,
headings, links, numbers), and signs on the house front that got too long:

```bash
pip install pyyaml
python3 _src/languages/check.py      # all languages, or for example: check.py tr
```

Please write as you would say it to a neighbour, not word for word. German names people meet on their letters
and signs (Hausverwaltung, Betriebskosten, Nachzahlung) stay in brackets, so they can be recognised.

To add a language: copy the folder of another one and its two files in `_data/i18n/` and `_data/calculator/`,
translate them, add a line to `_data/languages.yml`, a scope to `_config.yml` and a `resources/manifest-<code>.json`, and
make a landmark for it (below). If its letters are not in our fonts, add one to `assets/fonts/` and a line under
"Languages" in `site.css`. A language written from right to left needs `dir: rtl`; the pages then turn around by themselves.

When somebody changes the language, its landmark flies in, turns around once and says hello, while the new page loads
behind it; the page opens at the same place where they were reading. The landmarks are modelled in
`front/landmarks.py`: one function per language. One turn is a film of 1.8 seconds with 60 pictures a second, so that
it runs smoothly; `site/film.js` shows it with a see-through background. People who asked their device for less motion
simply get the other page.

```bash
cd _src/front && python landmarks.py tr 520 20 1 0 108 && python film_files.py landmarks out/landmarks ../../assets   # needs ffmpeg
```

## The seasons

The site changes with the calendar: winter is December to February, then spring, summer and autumn,
three months each. The head of every page picks the season before the first paint
(`_includes/head.html` sets `data-season` on `<html>`), `assets/css/seasons.css` holds each season's
look, and `site/seasons.js` adds what moves. From 1 December to 6 January the site
also wears its Christmas dress: the Christmas photo, fairy lights, candlelight in the arched windows.
The 3D map follows the season too (`building-3d/main.js`, `ground.js` and `textures.js`).

To look at a season out of season, add `?season=winter` (or `spring`, `summer`, `autumn`) to any
address. It stays for that browser tab; `?season=auto` goes back to the calendar.

The pictures a season uses are in `assets/img/seasons/<season>/`. They are rendered by the scripts in
`seasons/`, at twice the size they are shown at, so they only need running again to change a picture:

```bash
pip install numpy scipy pillow
for s in winter_snow winter_glass winter_lights spring_rain summer_light autumn_light; do python3 _src/seasons/$s.py assets/img/seasons; done
```

- `seasons/render.py`: noise that repeats seamlessly, and snow shaded as a lit surface
- `seasons/winter_snow.py`, `winter_glass.py`, `winter_lights.py`: the snow on ledges and arches, the frost and icicles, the fairy lights
- `seasons/spring_rain.py`: the rain on the photo's glass (a picture of how far each drop bends the view, used by a filter in `_includes/season-defs.html`, and the light on the drops), a drop running down, a drop hanging from an edge, beads on the painted arches, and the wet tops of the brick walls
- `seasons/summer_light.py`: light thrown off the river onto the brick (worked out by following rays of sun through a rippled surface) and the shade of leaves, whose flecks of sun are small pictures of the sun's disc
- `seasons/autumn_light.py`: the long shadow of a tree's branches in a low sun, and mist over the river

The seasons show weather and light rather than drawn things: winter's snow lies on the edges as a
lit surface, spring is a shower, summer is light, autumn a low sun. Leaves, petals or flowers drawn
as objects did not hold up at the size they appear, so there are none.

## The house front and the snow globe on the home page

The windows of the house front are the menu of the home page. What is written on the signs, and where each window
leads, is in `_data/i18n/` and `_data/front.yml`. The front has snow on it in winter, tulips,
geraniums or pumpkins on the window sills in the other seasons, and lights in the evening in the dark appearance.

Every window is also a short film: the lamp goes on, the dog gives a high five. It plays when somebody scrolls the
window into view, while the mouse, a finger or the keyboard is on it, and now and then while somebody moves about the page
(`site/windows.js`). It starts and ends with the still picture. What happens when is in the function `act(t)` of each scene
in `front/windows.py`, with `t` in seconds from 0 to 4; at 0 and at 4 everything has to be in its first place. To try a
change quickly, small and rough: `python films.py doctor 288 6 2 10 0 240` renders every tenth picture.

The large window with the snow globe opens the map. "Find a door" hangs as a small sign under the roof; when it is tapped,
the bricks around it move aside and it grows into the search (`site/finder.js`). Typing a door number there turns the
building in the globe until that wing is in front. The wall only fits together if everything is a whole number of bricks:
8 bricks across and 30 courses down for one window (0.30 x 0.11 each), an even number of courses for anything in between.

The building in the snow globe has the shape of the 3D map (`building-3d/geometry.js`). It is a real 3D model that the
browser draws anew for every picture on the screen, so it turns smoothly (`site/globe-model.js`, WebGL 2, without a library).
The light from the sky, the lamps and the windows is worked out ahead of time by `front/globe_model.py` and stored with the
model in `assets/img/globe/*.bin`; only the sun and its shadows are drawn live. Browsers that cannot do this show a picture.

All pictures are modelled and rendered by the scripts in `front/`, with Blender's Python module. They only need
running again to change a picture (`front/render.sh` says how, and renders all of them):

- `front/toys.py`: materials, trees, snow and the wooden neighbours
- `front/windows.py`: the eight windows and what goes on behind them
- `front/street.py`: the street, the roof and the flower boxes, for every season
- `front/niche.py`: the large window that the snow globe stands in, and a piece of bare wall
- `front/globe.py`: the building, the glass and the foot of the snow globe
- `front/globe_model.py`: the building as a 3D model with its light, for the browser
- `front/films.py`: the films behind the windows, by day and by night
- `front/landmarks.py`: the landmarks of the languages
- `front/pictures.py`: turns the renders into the files in `assets/img/front/` and `assets/img/globe/`
- `front/film_files.py`: writes the films in `assets/film/` (with ffmpeg) and puts the same room into the still pictures

## Santa, until 1 January 2027

On the home page, the small Santa in the Christmas photo comes to life: he lifts out of the photo in 3D, flies
round, waves, and flies away until he is the small Santa in the photo again. He flies when somebody arrives
at the page, and again when the Santa in the photo is tapped. He does not fly for people who asked their
device for less motion, and he leaves at once when somebody opens the menu, types a door number or presses Escape.

He stops by himself at the end of 1 January 2027 (`data-santa-until` in `_layouts/home.html`): from then on his
files are no longer fetched. To have him back another year, change that date.

- `site/santa.js`: when he flies and when he does not
- `santa/flight.js`: the way he flies, the light and the snow behind him; built into `assets/js/santa.js`, which is fetched along with the photo, so that he can set off at once
- `santa/model.js`: his bones and how he moves; the sign on the back of the sleigh is a door number, 24.12
- `santa/sculpt.py`: sculpts Santa, the reindeer and the sleigh and writes them to `assets/js/santa.bin`
- `santa/photo.py`: the bit of river behind the painted Santa, shown while he is away. If the Christmas photo is ever replaced, run it again and change `PAINTED` in `santa/flight.js` and the place of `.santa-again` in `assets/css/seasons.css`

```bash
pip install numpy scipy scikit-image pyfqmr matplotlib opencv-python-headless pillow
python3 _src/santa/sculpt.py assets/js/santa.bin
python3 _src/santa/photo.py assets/img/hero-winter-1536.webp assets/img/seasons/winter/santa-gone.webp
npm run build:santa
```
