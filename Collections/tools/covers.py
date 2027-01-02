# Renders the word covers of Decenni (decade-<slug>.png) and Generi
# (genre-tv-<slug>.png, genre-movie-<slug>.png) and In Base Alla Cronologia (history-<slug>.png) into Collections/covers.
# Decenni and the history covers sit on poster walls (the history ones can use the tools/.posters cache made by the first run).
# Usage: python3 Collections/tools/covers.py (Decenni and history covers need TMDB_API_KEY once, to fetch popular posters into tools/.posters)
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import posters

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'covers')
FONT = '/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Black.otf'
CAPTION_FONT = '/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Bold.otf'
SS = 2


def hex2rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def background(w, h, stops, shade=1.0):
    a, b = np.array(hex2rgb(stops[0]), np.float32) * shade, np.array(hex2rgb(stops[1]), np.float32) * shade
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.clip((x / w) * 0.6 + (1 - y / h) * 0.4, 0, 1)[..., None]
    img = a * (1 - t) + b * t
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    img *= (1 - 0.35 * np.clip(d - 0.4, 0, 1))[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


def fitted(d, text, path, size, maxw):
    font = ImageFont.truetype(path, size)
    b = d.textbbox((0, 0), text, font=font)
    if b[2] - b[0] > maxw:
        font = ImageFont.truetype(path, int(size * maxw / (b[2] - b[0])))
        b = d.textbbox((0, 0), text, font=font)
    return font, b


def icon(d, kind, h, fill):
    # small corner mark: a screen on a stand for series, a film strip for films
    s, m = int(h * 0.11), int(h * 0.07)
    if kind == 'TV':
        d.rounded_rectangle((m, m, m + s * 1.4, m + s), radius=s // 8, outline=fill, width=max(2, s // 10))
        d.line((m + s * 0.5, m + s * 1.2, m + s * 0.9, m + s * 1.2), fill=fill, width=max(2, s // 10))
        d.line((m + s * 0.7, m + s, m + s * 0.7, m + s * 1.2), fill=fill, width=max(2, s // 10))
    else:
        d.rectangle((m, m, m + s * 1.4, m + s), fill=fill)
        hole = s // 7
        for i in range(5):
            x = m + s * 0.12 + i * s * 0.28
            for y in (m + s * 0.08, m + s - s * 0.08 - hole):
                d.rectangle((x, y, x + hole, y + hole), fill=(0, 0, 0, 0))
        d.rectangle((m + s * 0.3, m + s * 0.32, m + s * 1.1, m + s * 0.68), fill=(0, 0, 0, 0))


def cover(name, label, caption, stops, glow, colour, size, W, H, prefix=None, kind=None, shade=1.0, base=None, mark=None, dy=0, maxw=0.82):
    w, h = W * SS, H * SS
    img = base(w, h) if base else background(w, h, stops, shade)  # base: a ready background; mark(w, h, top): a layer over the text; dy: moves the text down
    text = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(text)
    if kind:
        icon(d, kind, h, hex2rgb(colour) + (200,))
    # label lines: the widest sets the size; a word starting with "+" keeps it, the others are drawn smaller
    rows = [[(t.lstrip('+'), t.startswith('+')) for t in line.split(' ')] for line in label.split('\n')]
    plain = [' '.join(t for t, _ in r) for r in rows]
    widest = max(plain, key=lambda t: d.textlength(t, font=ImageFont.truetype(FONT, 100)))
    big, _ = fitted(d, widest, FONT, int(h * size), w * maxw)
    small = ImageFont.truetype(FONT, int(big.size / 1.3))
    mixed = any(big for r in rows for _, big in r) and any(not big for r in rows for _, big in r)
    fnt = lambda isbig: big if isbig or not mixed else small
    ink = lambda r: d.textbbox((0, 0), ' '.join(t for t, _ in r), font=fnt(r[0][1]))  # a one-size row: its ink box
    widths = [ink(r)[2] - ink(r)[0] if not mixed else sum(d.textlength(t + ' ', font=fnt(k)) for t, k in r) - d.textlength(' ', font=fnt(r[-1][1])) for r in rows]
    ascents = [ink(r)[3] - ink(r)[1] if not mixed else max(-d.textbbox((0, 0), t, font=fnt(k), anchor='ls')[1] for t, k in r) for r in rows]
    gaps = int(big.size * 0.25)
    nh = sum(ascents) + gaps * (len(rows) - 1)
    if prefix:  # small line above the label (PRE ’70), so the label keeps its size
        pfont = ImageFont.truetype(FONT, int(h * size / 3))
        pb = d.textbbox((0, 0), prefix, font=pfont)
        ph, pgap = pb[3] - pb[1], int(h * 0.02)
    else:
        ph = pgap = 0
    if caption:
        cfont, cb = fitted(d, caption, CAPTION_FONT, int(h * 0.075), w * 0.86)
        ch, gap = cb[3] - cb[1], int(h * 0.06)
    else:
        ch = gap = 0
    top = (h - (ph + pgap + nh + gap + ch)) // 2 + dy
    if prefix:
        d.text(((w - (pb[2] - pb[0])) // 2 - pb[0], top - pb[1]), prefix, font=pfont, fill=hex2rgb(colour) + (255,))
        top += ph + pgap
    y = top
    for r, rw, asc in zip(rows, widths, ascents):
        if not mixed:
            b = ink(r)
            d.text(((w - rw) // 2 - b[0], y - b[1]), ' '.join(t for t, _ in r), font=big, fill=hex2rgb(colour) + (255,))
        else:
            x = (w - rw) / 2
            for t, k in r:
                d.text((x, y + asc), t, font=fnt(k), fill=hex2rgb(colour) + (255,), anchor='ls')
                x += d.textlength(t + ' ', font=fnt(k))
        y += asc + gaps
    if caption:
        d.text(((w - (cb[2] - cb[0])) // 2 - cb[0], top + nh + gap - cb[1]), caption, font=cfont,
               fill=hex2rgb(colour) + (200,))

    halo = Image.new('RGBA', (w, h), hex2rgb(glow) + (0,))
    halo.putalpha(text.getchannel('A').filter(ImageFilter.GaussianBlur(w / 45)).point(lambda v: int(v * 0.8)))
    img.alpha_composite(halo)
    img.alpha_composite(text)
    if mark:
        img.alpha_composite(mark(w, h, top))
    img.resize((W, H), Image.LANCZOS).convert('RGB').save(os.path.join(OUT, name + '.png'), optimize=True)


def load(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as f:
        return json.load(f)


def wall(key, queries, stops, ghost=None, shade=1.0, grey=False, overlay=None):
    """A cover() base: the gradient under a wall of the posters of `queries` (posters.fetch), plus a faint ghost(w) icon layer and an overlay(img)."""
    def make(w, h):
        img = posters.wall(posters.fetch(key, queries), background(w, h, stops, 0.9 * shade), grey)
        if ghost:
            img.alpha_composite(ghost(w))
        if overlay:
            overlay(img)
        return img
    return make


def textured(kind):
    """An overlay(img): film perforations (MOVIE) or scan lines and a frame (TV), and a frosted panel for the text."""
    def draw(img):
        w = img.width
        tex = Image.new('RGBA', img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(tex)
        if kind == 'MOVIE':
            hole, pitch = int(w * 0.035), int(w * 0.07)
            for x in (int(w * 0.03), w - int(w * 0.03) - hole):
                d.rectangle((x - hole // 2, 0, x + hole + hole // 2, w), fill=(0, 0, 0, 70))
                for y in range(int(pitch * 0.4), w, pitch):
                    d.rounded_rectangle((x, y, x + hole, y + int(hole * 1.3)), radius=hole // 4, fill=(255, 255, 255, 120))
        else:
            for y in range(0, w, int(w * 0.012)):
                d.line((0, y, w, y), fill=(255, 255, 255, 14), width=2)
            d.rounded_rectangle((w * 0.05, w * 0.05, w * 0.95, w * 0.95), radius=w * 0.05, outline=(255, 255, 255, 60), width=int(w * 0.008))
        img.alpha_composite(tex)
        panel = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(panel).rounded_rectangle((w * 0.12, w * 0.28, w * 0.88, w * 0.72), radius=w * 0.04, fill=(0, 0, 0, 80),
                                                outline=(255, 255, 255, 70), width=int(w * 0.004))
        img.alpha_composite(panel.filter(ImageFilter.GaussianBlur(1)))
    return draw


# Generi: one cover per collection on a wall of the genre's posters (its first tab's filters) with a texture and a frosted panel for the label;
# films get a darker gradient, both a corner icon
DISCOVER = {'withGenres': 'with_genres', 'withoutGenres': 'without_genres', 'withKeywords': 'with_keywords', 'withoutKeywords': 'without_keywords'}
for g in load('genres.json'):
    for kind, shade in (('TV', 1.0), ('MOVIE', 0.55)):
        caption = g['caption'][kind] if isinstance(g['caption'], dict) else g['caption']
        tab = [t[2] for t in g['sources'] if t[0] == kind][0]
        params = {'vote_count.gte': 100 if kind == 'MOVIE' else 50}
        params.update({DISCOVER[k]: v for k, v in tab.items() if k in DISCOVER})
        if len(tab.get('withOriginCountry', '-' * 99)) < 12:  # a short list (JP), not "every country but Japan"
            params['with_origin_country'] = tab['withOriginCountry']
        cover('genre-%s-%s' % (kind.lower(), g['slug']), g['label'], caption, g['bg'], g['glow'], '#FFFFFF', 0.2,
              512, 512, kind=kind, maxw=0.6,
              base=wall('gen-%s-%s' % (kind.lower(), g['slug']), [('movie' if kind == 'MOVIE' else 'tv', params)], g['bg'], shade=shade, overlay=textured(kind)))


# In Base Alla Cronologia: a tilted wall of popular posters per kind under the gradient, a faint kind icon, an action mark above the text
def era_icon(slug, w, cx, cy, s, stroke, alpha=255, rot=0):
    """A white line icon of the decade on a transparent w x w layer: film reel, vinyl, VHS, CRT TV, DVD, smartphone, streaming play."""
    L = Image.new('RGBA', (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    c = (255, 255, 255, alpha)
    thin = max(2, stroke // 2)
    x0, y0 = cx - s / 2, cy - s / 2
    circ = lambda x, y, r, **k: d.ellipse((x - r, y - r, x + r, y + r), **k)
    if slug == 'pre-1970':
        circ(cx, cy, s * 0.5, outline=c, width=stroke)
        circ(cx, cy, s * 0.09, outline=c, width=stroke)
        for i in range(5):
            a = math.pi * 2 * i / 5 - math.pi / 2
            circ(cx + s * 0.28 * math.cos(a), cy + s * 0.28 * math.sin(a), s * 0.1, outline=c, width=stroke)
    elif slug == '1970':
        circ(cx, cy, s * 0.5, outline=c, width=stroke)
        for r in (0.38, 0.3):
            circ(cx, cy, s * r, outline=c, width=thin)
        circ(cx, cy, s * 0.16, outline=c, width=stroke)
        circ(cx, cy, s * 0.03, fill=c)
    elif slug == '1980':
        d.rounded_rectangle((x0, y0 + s * 0.15, x0 + s, y0 + s * 0.85), radius=s * 0.05, outline=c, width=stroke)
        d.rounded_rectangle((x0 + s * 0.1, y0 + s * 0.25, x0 + s * 0.9, y0 + s * 0.5), radius=s * 0.03, outline=c, width=thin)
        for dx in (0.3, 0.7):
            circ(x0 + s * dx, y0 + s * 0.38, s * 0.07, outline=c, width=thin)
        d.polygon([(x0 + s * 0.2, y0 + s * 0.85), (x0 + s * 0.3, y0 + s * 0.62), (x0 + s * 0.7, y0 + s * 0.62), (x0 + s * 0.8, y0 + s * 0.85)], outline=c, width=stroke)
    elif slug == '1990':
        d.rounded_rectangle((x0, y0 + s * 0.22, x0 + s, y0 + s * 0.95), radius=s * 0.08, outline=c, width=stroke)
        d.rounded_rectangle((x0 + s * 0.08, y0 + s * 0.3, x0 + s * 0.68, y0 + s * 0.87), radius=s * 0.12, outline=c, width=thin)
        circ(x0 + s * 0.84, y0 + s * 0.42, s * 0.04, outline=c, width=thin)
        circ(x0 + s * 0.84, y0 + s * 0.58, s * 0.04, outline=c, width=thin)
        d.line((cx, y0 + s * 0.22, x0 + s * 0.3, y0 + s * 0.02), fill=c, width=stroke)
        d.line((cx, y0 + s * 0.22, x0 + s * 0.72, y0 + s * 0.02), fill=c, width=stroke)
    elif slug == '2000':
        circ(cx, cy, s * 0.5, outline=c, width=stroke)
        circ(cx, cy, s * 0.14, outline=c, width=stroke)
        circ(cx, cy, s * 0.3, outline=c, width=thin)
        d.arc((cx - s * 0.42, cy - s * 0.42, cx + s * 0.42, cy + s * 0.42), start=200, end=250, fill=c, width=stroke)
    elif slug == '2010':
        d.rounded_rectangle((cx - s * 0.28, y0, cx + s * 0.28, y0 + s), radius=s * 0.08, outline=c, width=stroke)
        d.line((cx - s * 0.08, y0 + s * 0.06, cx + s * 0.08, y0 + s * 0.06), fill=c, width=stroke)
        d.polygon([(cx - s * 0.08, cy - s * 0.1), (cx - s * 0.08, cy + s * 0.1), (cx + s * 0.12, cy)], outline=c, width=stroke)
    else:
        circ(cx, cy, s * 0.5, outline=c, width=stroke)
        d.polygon([(cx - s * 0.12, cy - s * 0.2), (cx - s * 0.12, cy + s * 0.2), (cx + s * 0.22, cy)], outline=c, width=stroke)
        d.arc((cx - s * 0.62, cy - s * 0.62, cx + s * 0.62, cy + s * 0.62), start=-35, end=35, fill=c, width=thin)
    return L.rotate(rot, center=(cx, cy), resample=Image.BICUBIC) if rot else L


def glyph(kind, w, cx, cy, s, stroke, alpha=255, rot=0):
    """A white line icon on a transparent w x w layer: movies (clapperboard), series (TV), anime (sparkles), next (>>), rewatch (replay arrow)."""
    L = Image.new('RGBA', (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    c = (255, 255, 255, alpha)
    x0, y0 = cx - s / 2, cy - s / 2
    if kind == 'movies':
        d.rounded_rectangle((x0, y0 + s * 0.28, x0 + s, y0 + s * 0.95), radius=s * 0.05, outline=c, width=stroke)
        d.rounded_rectangle((x0, y0 + s * 0.05, x0 + s, y0 + s * 0.28), radius=s * 0.04, outline=c, width=stroke)
        for i in range(4):
            xa = x0 + s * (0.1 + i * 0.25)
            d.line((xa, y0 + s * 0.28, xa + s * 0.14, y0 + s * 0.05), fill=c, width=stroke)
    elif kind == 'series':
        d.rounded_rectangle((x0, y0 + s * 0.08, x0 + s, y0 + s * 0.78), radius=s * 0.08, outline=c, width=stroke)
        d.line((x0 + s * 0.3, y0 + s * 0.95, x0 + s * 0.7, y0 + s * 0.95), fill=c, width=stroke)
        d.line((x0 + s * 0.5, y0 + s * 0.78, x0 + s * 0.5, y0 + s * 0.95), fill=c, width=stroke)
        d.polygon([(cx - s * 0.1, cy - s * 0.12), (cx - s * 0.1, cy + s * 0.2), (cx + s * 0.18, cy + s * 0.04)], outline=c, width=stroke)
    elif kind == 'anime':
        def star(px, py, r):
            d.polygon([(px + (r if i % 2 == 0 else r * 0.22) * math.cos(math.pi / 4 * i - math.pi / 2),
                        py + (r if i % 2 == 0 else r * 0.22) * math.sin(math.pi / 4 * i - math.pi / 2)) for i in range(8)], outline=c, width=stroke)
        star(cx, cy, s * 0.5)
        star(cx + s * 0.42, cy - s * 0.38, s * 0.18)
        star(cx - s * 0.4, cy + s * 0.4, s * 0.14)
    elif kind == 'next':
        for off in (-0.2, 0.2):
            d.line([(cx + s * (off - 0.15), cy - s * 0.35), (cx + s * (off + 0.15), cy), (cx + s * (off - 0.15), cy + s * 0.35)], fill=c, width=stroke, joint='curve')
    elif kind == 'rewatch':
        r = s * 0.42
        d.arc((cx - r, cy - r, cx + r, cy + r), start=-60, end=250, fill=c, width=stroke)
        a = math.radians(250)
        ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
        d.polygon([(ex - s * 0.2, ey - s * 0.02), (ex + s * 0.12, ey - s * 0.18), (ex + s * 0.12, ey + s * 0.2)], fill=c)
    return L.rotate(rot, center=(cx, cy), resample=Image.BICUBIC) if rot else L


HISTORY = {'movies': {}, 'series': {'without_genres': '16,10763,10764,10767'}, 'anime': {'with_genres': '16', 'with_origin_country': 'JP'}}
for h in load('cronologia.json'):
    kind, action = h['slug'].split('-')
    cover('history-' + h['slug'], h['label'], h['caption'], h['bg'], h['glow'], '#FFFFFF', 0.24, 512, 512,
          base=wall(kind, [('tv' if kind != 'movies' else 'movie', dict(HISTORY[kind], **{'vote_count.gte': 500}))], h['bg'],
                    lambda w: glyph(kind, w, w * 0.72, w * 0.27, w * 0.5, int(w * 0.022), alpha=75, rot=10), grey=action == 'rewatch'),
          dy=int(512 * SS * 0.06),
          mark=lambda w, hh, top, action=action: glyph(action, w, w / 2, top - w * 0.1, w * 0.12, int(w * 0.012), alpha=235))


def decade_queries(d):
    queries = []
    for kind, field, votes in (('movie', 'primary_release_date', 400), ('tv', 'first_air_date', 150)):
        params = {'vote_count.gte': votes}
        for bound in ('gte', 'lte'):
            if d[bound]:
                params['%s.%s' % (field, bound)] = d[bound]
        if kind == 'tv':
            params['without_genres'] = '10763,10764,10767'
        queries.append((kind, params))
    return queries


# Decenni: the same poster wall with the decade's own posters and an icon of its era
for d in load('decades.json'):
    cover('decade-' + d['slug'], d['label'], d['caption'], d['bg'], d['glow'], d['colour'], 0.36, 512, 512, d.get('prefix'),
          base=wall(d['slug'], decade_queries(d), d['bg'],
                    lambda w, d=d: era_icon(d['slug'], w, w * 0.72, w * 0.27, w * 0.5, int(w * 0.022), alpha=75, rot=10)))
