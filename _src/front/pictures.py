# Turns the finished renders into the pictures the site uses: python pictures.py <folder with the renders> <assets/img>
import os, sys, math
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from whiter import bright
OUT, IMG = sys.argv[1], sys.argv[2]
missing = []
def newer(src, dst): return not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)
def load(name):
    p = f'{OUT}/{name}.png'
    if not os.path.exists(p): missing.append(name); return None, p
    im = Image.open(p); return (bright(im) if light == 'day' and (name.startswith(('win-', 'niche-')) and 'plain' not in name or name in ('roof-winter-day', 'ground-winter-day')) else im), p
def save(im, path, quality=80, alpha=100): im.save(path, 'WEBP', quality=quality, alpha_quality=alpha, method=6)
SCENES = {'contacts': 'broken', 'garbage': 'bins', 'heating': 'money', 'questions': 'ask', 'missing': 'door', 'nearby': 'doctor', 'manuals': 'works', 'smart': 'smart'}
for light in ('day', 'night'):
    for name, scene in SCENES.items():  # the windows
        for src, dst in ((f'win-{scene}-{light}', f'{name}-winter-{light}'), (f'win-{scene}-plain-{light}', f'{name}-{light}')):
            im, p = load(src); to = f'{IMG}/front/{dst}.webp'
            if im and newer(p, to): save(im, to)
    for shape in ('low', 'tall'):  # the large window for the snow globe, and the bare wall
        for src, dst in ((f'niche-{shape}-{light}', f'map-{shape}-winter-{light}'), (f'niche-{shape}-plain-{light}', f'map-{shape}-{light}')):
            im, p = load(src); to = f'{IMG}/front/{dst}.webp'
            if im and newer(p, to): save(im, to)
    im, p = load(f'wall-{light}'); to = f'{IMG}/front/wall-{light}.webp'
    if im and newer(p, to): save(im, to)
    for src, dst in ((f'roof-winter-{light}', f'roof-winter-{light}'), (f'roof-summer-{light}', f'roof-{light}')):
        im, p = load(src); to = f'{IMG}/front/{dst}.webp'
        if im and newer(p, to):
            if im.height > 317: im = im.crop((0, im.height-317, im.width, im.height))  # both roofs as high as the winter one
            save(im, to)
    for season in ('spring', 'summer', 'autumn', 'winter'):
        if season != 'winter':
            im, p = load(f'sill-{season}-{light}'); to = f'{IMG}/front/sill-{season}-{light}.webp'
            if im and newer(p, to): save(im, to, 84)
        im, p = load(f'ground-{season}-{light}')
        if not im or im.width < 4800: im and missing.append(f'ground-{season}-{light} (only a test)')
        if im and newer(p, f'{IMG}/front/street-{season}-{light}-l.webp'):  # eight windows wide; narrower screens get the middle of it
            tile = im.width//8
            for size, tiles, width in (('s', 2, 1000), ('m', 4, 1920), ('l', 8, 3200)):
                part = im.crop((im.width//2-tile*tiles//2, 0, im.width//2+tile*tiles//2, im.height)); part = part.resize((width, round(part.height*width/part.width)), Image.LANCZOS)
                save(part, f'{IMG}/front/street-{season}-{light}-{size}.webp', 76)
    # the snow globe: stand, glass (only what is above the golden ring), and the building
    im, p = load(f'stand-{light}'); to = f'{IMG}/globe/stand-{light}.webp'
    if im and newer(p, to): save(im.resize((880, 986), Image.LANCZOS), to, 82, 80)  # taller than the rest, by 6 % above and below
    im, p = load(f'glass-{light}'); to = f'{IMG}/globe/glass-{light}.webp'
    if im and newer(p, to):
        a = np.asarray(im.convert('RGBA')).astype(float); s = a.shape[0]
        def see(X, Y, Z): L = math.hypot(13.5, 6.1); fy, fz = 13.5/L, -6.1/L; dy, dz = Y+13.5, Z-7.4; k = 84/36/(dy*fy+dz*fz); return (.5+X*k)*s, (.5-(dy*-fz+dz*fy)*k)*s
        ring = np.array([see(2.7*math.cos(t), 2.7*math.sin(t), 0) for t in np.linspace(0, 2*math.pi, 1441)]); low = np.zeros(s)
        for x in range(s): near = np.abs(ring[:, 0]-x) < 1.6; low[x] = ring[near, 1].max() if near.any() else s  # beside the ring the ball ends by itself
        mask = Image.fromarray(((np.arange(s)[:, None] < low[None, :])*255).astype('uint8')).filter(ImageFilter.GaussianBlur(1))
        a[..., 3] *= np.asarray(mask)/255*.9; save(Image.fromarray(a.clip(0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.1)).resize((880, 880), Image.LANCZOS), to, 60, 30)
    im, p = load(f'house-{light}'); to = f'{IMG}/globe/house-{light}.webp'
    if im and newer(p, to): save(im, to, 82)
print('missing:', ', '.join(missing) or 'nothing')
