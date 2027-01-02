# Poster walls for the covers: popular posters from TMDB's discover (TMDB_API_KEY, needed once per wall; the paths and
# images are cached in tools/.posters, git-ignored) tilted over a gradient. Used by covers.py and brands.py.
import json, math, os, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.posters')


def fetch(key, queries, total=16):
    """The posters of `queries` ([(movie|tv, discover params)], their results interleaved, `total` in all), cached under `key`."""
    os.makedirs(CACHE, exist_ok=True)
    cache = os.path.join(CACHE, key + '.json')
    if not os.path.exists(cache):
        per, lists = total // len(queries), []
        for kind, params in queries:
            paths = []
            for votes in (None, 10, 1):  # a small catalogue (Italian networks) needs a lower vote minimum
                p = dict({'api_key': os.environ['TMDB_API_KEY'], 'sort_by': 'popularity.desc', 'language': 'it-IT'}, **params)
                if votes:
                    p['vote_count.gte'] = votes
                data = json.load(urllib.request.urlopen('https://api.themoviedb.org/3/discover/%s?%s' % (kind, urllib.parse.urlencode(p)), timeout=20))
                paths = [r['poster_path'] for r in data['results'] if r.get('poster_path')][:per]
                if len(paths) >= min(per, 12):
                    break
            lists.append(paths)
        with open(cache, 'w') as f:
            json.dump([p for group in zip(*lists) for p in group], f)
    with open(cache) as f:
        paths = json.load(f)
    out = []
    for p in paths:
        local = os.path.join(CACHE, p.strip('/'))
        if not os.path.exists(local):
            urllib.request.urlretrieve('https://image.tmdb.org/t/p/w342' + p, local)
        out.append(Image.open(local).convert('RGB'))
    return out


def wall(ps, base, grey=False):
    """A tilted wall of the posters `ps` mixed into `base` (a gradient, RGBA, w x w), dark in the middle where the text goes. grey: flat and warm."""
    w = base.width
    pw, ph, gap = int(w * 0.27), int(w * 0.4), int(w * 0.015)
    tiles = Image.new('RGBA', (int(w * 1.6), int(w * 1.6)), (0, 0, 0, 0))
    i = 0
    for row in range(5):
        for col in range(6):
            tiles.alpha_composite(ps[i % len(ps)].resize((pw, ph), Image.LANCZOS).convert('RGBA'),
                                  (int(col * (pw + gap) - (row % 2) * pw * 0.5), int(row * (ph + gap))))
            i += 1 + (row % 2)
    tiles = tiles.rotate(-12, resample=Image.BICUBIC, center=(tiles.width // 2, tiles.height // 2))
    ox, oy = (tiles.width - w) // 2, (tiles.height - w) // 2
    arr = np.asarray(tiles.crop((ox, oy, ox + w, oy + w)).convert('RGB'), np.float32)
    if grey:
        arr = arr.mean(axis=2, keepdims=True).repeat(3, axis=2) * np.array([1.0, 0.9, 0.75], np.float32)
    img = Image.fromarray(np.clip(arr * 0.35 + np.asarray(base.convert('RGB'), np.float32) * 0.55, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    band = Image.new('RGBA', (w, w), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for y in range(w):
        bd.line((0, y, w, y), fill=(0, 0, 0, int(150 * math.exp(-((y - w * 0.5) / (w * 0.28)) ** 2))))
    img.alpha_composite(band)
    return img
