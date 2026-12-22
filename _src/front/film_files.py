# Turns the pictures from films.py and landmarks.py into the films the site uses, each as .mp4 and as .webm (for browsers without H.264):
#   python film_files.py windows <out/films> <out> <assets>      assets/film/windows/<page>-<day or night>, and the room in the still pictures
#   python film_files.py landmarks <out/landmarks> <assets>      assets/film/landmarks/<code>: above the colours, below what is see-through
# Needs ffmpeg with libx264 and libvpx-vp9.
import sys, os, re, subprocess
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from whiter import bright
FPS = 60
def film(path, frames, w, h, crf, crf9):
    os.makedirs(os.path.dirname(path), exist_ok=True); tag = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-', '-filter_complex', '[0:v]scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,split[a][b]',
           '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryslow', '-crf', str(crf), '-profile:v', 'high', '-g', '600', *tag, '-movflags', '+faststart', path+'.mp4',
           '-map', '[b]', '-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', str(crf9), '-row-mt', '1', '-cpu-used', '2', '-g', '600', *tag, path+'.webm']
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f)
    p.stdin.close(); assert p.wait() == 0; print(path, *(f'{os.path.getsize(path+e)//1024} KB' for e in ('.mp4', '.webm')), flush=True)
def windows(src, out, assets):
    PAGES = {'contacts': 'broken', 'garbage': 'bins', 'heating': 'money', 'questions': 'ask', 'missing': 'door', 'nearby': 'doctor', 'manuals': 'works', 'smart': 'smart'}; X, Y, W, H = 124, 108, 328, 440; missing = []
    for page, scene in PAGES.items():
        for light in ('day', 'night'):
            d = f'{src}/{scene}-{light}'; parts = {int(f[:3]): f for f in os.listdir(d) if f[:3].isdigit()} if os.path.isdir(d) else {}
            if not all(os.path.exists(f'{src}/{scene}-done-{p}') for p in ('0-120-1', '120-240-1')) or 0 not in parts: missing.append(f'{scene}-{light}'); continue
            rest = np.asarray(Image.open(f'{d}/{parts[0]}').convert('RGB')).astype(np.float32); assert rest.shape == (H, W, 3)
            def frames():
                for k in range(240):
                    a = rest
                    if k and k in parts:  # soft edges, except where the part ends at the edge of the glass
                        x, y = (int(v) for v in parts[k][4:-4].split('-')); p = np.asarray(Image.open(f'{d}/{parts[k]}').convert('RGB')).astype(np.float32); h, w = p.shape[:2]; x -= X; y -= Y; n = 12
                        ramp = lambda size, a, b: np.minimum(1 if a else np.minimum((np.arange(size)+1)/n, 1), 1 if b else np.minimum((size-np.arange(size))/n, 1))*np.ones(size)
                        m = (ramp(h, y <= 0, y+h >= H)[:, None]*ramp(w, x <= 0, x+w >= W)[None, :])[..., None]; a = rest.copy(); a[y:y+h, x:x+w] = a[y:y+h, x:x+w]*(1-m)+p*m
                    yield (a+.5).clip(0, 255).astype(np.uint8).tobytes()
            film(f'{assets}/film/windows/{page}-{light}', frames(), W, H, 18, 29)
            # the still pictures show the same room, with snow outside and without
            yy, xx = np.mgrid[0:792, 0:576]; r = 163.0; inside = ((abs(xx+.5-288) < r) & (yy >= 275.6) & (yy < 546)) | (((xx+.5-288)**2+(yy+.5-275.6)**2) < r*r); glass = np.asarray(Image.fromarray((inside*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8))).astype(np.float32)[..., None]/255
            for name, to in ((f'win-{scene}-plain-{light}', f'{page}-{light}'), (f'win-{scene}-{light}', f'{page}-winter-{light}')):
                still = np.asarray(Image.open(f'{out}/{name}.png').convert('RGB')).astype(np.float32); m = glass.copy()
                if 'winter' in to:
                    snow = Image.open(f'{out}/snow-{scene}.png').convert('RGBA'); a = np.asarray(snow).astype(np.float32)[..., 3:]/255; m *= 1-a
                    if light == 'day': still = np.asarray(bright(Image.fromarray(still.astype(np.uint8)))).astype(np.float32)
                room = still.copy(); room[Y:Y+H, X:X+W] = rest; done = still*(1-m)+room*m; im = Image.fromarray((done+.5).clip(0, 255).astype(np.uint8)); im.save(f'{assets}/img/front/{to}.webp', 'WEBP', quality=80, method=6)
                if 'winter' in to:  # the snow on the sill lies in front of the film
                    cut = np.concatenate([np.asarray(im), (a*255).astype(np.uint8)], 2)[490:548, X:X+W]; Image.fromarray(cut, 'RGBA').save(f'{assets}/img/front/snow-{page}-{light}.webp', 'WEBP', quality=80, alpha_quality=90, method=6)
    print('missing:', ', '.join(missing) or 'nothing')
def landmarks(src, assets):
    N, S = 108, 512; missing = []
    for code in sorted({f.split('-')[0] for f in os.listdir(src)}):
        names = [f'{src}/{code}-{k:03d}.png' for k in range(N)]; gone = [n for n in names if not os.path.exists(n)]
        if gone: missing.append(f'{code} ({len(gone)})'); continue
        def frames():
            for n in names:
                im = Image.open(n).convert('RGBA'); a = np.asarray(im).astype(np.float32)/255; pre = np.concatenate([a[..., :3]*a[..., 3:], a[..., 3:]], 2); pre = np.stack([np.asarray(Image.fromarray(pre[..., c]).resize((S, S), Image.LANCZOS)) for c in range(4)], 2).clip(0, 1)
                rgb, al = pre[..., :3], pre[..., 3:]; fill, weight = rgb.copy(), al.copy()  # the colours run on a little beyond the edge, so that nothing dark shows there
                for s in (2, 5, 12, 40):
                    b = np.stack([np.asarray(Image.fromarray((pre[..., c]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(s))) for c in range(4)], 2)/255; g = np.minimum(1-weight, b[..., 3:]*4).clip(0, 1); fill += b[..., :3]/np.maximum(b[..., 3:], 1e-4)*g; weight += g
                fill = fill/np.maximum(weight, 1e-3); both = np.concatenate([fill, np.repeat(al, 3, 2)], 0); yield (both*255+.5).clip(0, 255).astype(np.uint8).tobytes()
        film(f'{assets}/film/landmarks/{code}', frames(), S, 2*S, 24, 36)
        first = Image.open(names[0]).convert('RGBA'); first.resize((S, S), Image.LANCZOS).save(f'{assets}/img/landmarks/{code}-large.webp', quality=84, alpha_quality=92, method=6)
        first.resize((192, 192), Image.LANCZOS).filter(ImageFilter.UnsharpMask(.8, 60, 0)).save(f'{assets}/img/landmarks/{code}.webp', quality=86, method=6)
        # they all stand on the same ground, so flat ones sit low in the round button: how far up is its middle?
        a = np.asarray(first.getchannel('A'))/255.; rows = np.nonzero((a > .15).any(1))[0]; mass = (a.sum(1)*np.arange(len(a))).sum()/a.sum(); print(f'{code}: lift: {round(100*(((rows[0]+rows[-1]+1)/2*.9+mass*.1)/len(a)-.5))}   (_data/languages.yml)')
    print('missing:', ', '.join(missing) or 'nothing')
if __name__ == '__main__': {'windows': windows, 'landmarks': landmarks}[sys.argv[1]](*sys.argv[2:])
