"""Trace the supplied brand sheets (assets/brand/*.png) into public/brand/*.svg.

assets/brand/crops.json is the one list of what is traced. Each crop is enlarged, reduced to the
flat colours it is drawn in, and traced. Under the figure lies its own outline, widened and filled
with the page cream: the sticker edge that keeps Charly's dark lines visible on a dark page.

    python3 -m venv /tmp/v && /tmp/v/bin/pip install vtracer==1.1.0 numpy==2.5.5 scipy==1.18.1 pillow==13.0.0
    /tmp/v/bin/python scripts/trace-brand.py [name ...]

"alone" leaves out what reaches into a crop from the figures beside it, and "behind" adds a wing the sheet
leaves out of a figure whose own face stays.

scripts/check-brand.mjs compares every result with its crop.
"""
import json, math, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import vtracer
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.cluster.vq import kmeans2

ROOT = Path(__file__).resolve().parent.parent
SHEETS, OUT = ROOT / "assets/brand", ROOT / "public/brand"
EDGE = "#FFF9F0"
# The brand's own colours; a traced colour this close to one of them is that colour.
BRAND = np.array([[0xFD, 0xB5, 0x15], [0xF9, 0xEB, 0xD7], [0x2A, 0x26, 0x27], [0xFF, 0xFF, 0xFF]], float)
SNAP = 28
GREY = np.array([0x9A, 0x98, 0x9C], float)
LINE = 26  # how much a thin line differs from its surroundings, of 255
ISLAND = 25  # the smallest patch of a dark tone, in pixels of the sheet
DARK = 66  # below this on every channel a colour is part of the dark drawing
OUTLINE = np.array([5, 4, 4], float)


def rgb_of(colour):
    return list(bytes.fromhex(colour[1:]))


def cleaned(mask, least):
    """The mask without its specks."""
    lab, n = nd.label(mask)
    return np.isin(lab, np.flatnonzero(np.bincount(lab.ravel(), minlength=n + 1) >= least)[int(not mask.all()):]) & mask


def disc(r):
    y, x = np.ogrid[-int(r):int(r) + 1, -int(r):int(r) + 1]
    return x * x + y * y <= r * r


def brush(x1, y1, x2, y2, up, thick):
    """A drawn line: bent upwards, thick in the middle, thin at both ends."""
    x, y = x1 + (x2 - x1) * .45, (y1 + y2) / 2 - up * 2
    return (f'<path d="M{x1:.1f} {y1:.1f}Q{x:.1f} {y - thick:.1f} {x2:.1f} {y2:.1f}Q{x + thick * .4:.1f} {y + thick:.1f} {x1:.1f} {y1:.1f}Z" '
            f'fill="#050404" stroke="#050404" stroke-width="{thick * .5:.1f}" stroke-linejoin="round"/>')


def eye(spec, scale):
    """Draw one eye. The sheets leave it half shut or without a pupil; this one is open.

    spec is the lid as drawn, from its left to its right end, and the height of the lowest white.
    The pupil is an egg that leans and hangs from the lid, like the one of the large Charly.
    """
    x1, y1, x2, y2, low = (v * scale for v in spec)
    w, lift = x2 - x1, (low - (y1 + y2) / 2) * .24
    a, b = y1 - lift * .65, y2 - lift
    high = low - (a + b) / 2
    left, right = x1 + w * .08, x2 - w * .02
    white = (f'<path d="M{left:.1f} {a:.1f}Q{x1 + w * .5:.1f} {(a + b) / 2 - w * .09:.1f} {right:.1f} {b:.1f}'
             f'C{x2 + w * .1:.1f} {b + high * .62:.1f} {x1 + w * .82:.1f} {low:.1f} {x1 + w * .53:.1f} {low:.1f}'
             f'C{x1 + w * .25:.1f} {low:.1f} {x1 + w * .06:.1f} {a + (low - a) * .52:.1f} {left:.1f} {a:.1f}Z" fill="#FFFFFF"/>')
    x, r, slope = x1 + w * .43, min(high * .41, w * .32), (b - a) / w
    top, deep = a + (x - x1) * slope - w * .03, high * .76
    pupil = (f'<path d="M{x - r * .93:.1f} {top - r * slope:.1f}'
             f'C{x - r * 1.16:.1f} {top + deep * .5:.1f} {x - r * .68:.1f} {top + deep:.1f} {x - r * .02:.1f} {top + deep:.1f}'
             f'C{x + r * .66:.1f} {top + deep:.1f} {x + r * 1.12:.1f} {top + deep * .48:.1f} {x + r * .94:.1f} {top + r * slope:.1f}Z" fill="#050404"/>')
    return [white, pupil, brush(x1, a + lift * .1, x2 + w * .01, b, w * .045, high * .13)]


def arc(x1, y1, x2, y2, up, thick):
    """A shut eye: a bow with round ends."""
    return (f'<path d="M{x1} {y1}Q{x1 + (x2 - x1) * .45:.1f} {(y1 + y2) / 2 - up * 2:.1f} {x2} {y2}" fill="none" stroke="#050404" stroke-width="{thick}" stroke-linecap="round"/>')


INK = 'fill="#050404" stroke="#050404" stroke-width=".7" stroke-linejoin="round"'
BROWS = [f'<path d="M70.2 69.4C70.6 62.4 75 57 80.4 57C84.8 57 88 59.8 88.8 63.2C84 61.4 80.2 61.6 76.8 63.4C74 65 71.8 67.2 70.2 69.4Z" {INK}/>',
         f'<path d="M100.2 64.6C100.4 60.6 102.6 57.4 105.8 57.4C109 57.4 111.4 60 112.4 63.4C109.6 61.6 107.4 61.2 105.2 61.6C103 62.1 101.4 63.2 100.2 64.6Z" {INK}/>']
NOSE = [brush(102.6, 88.8, 110, 89.2, 2.3, .95)]
SMILE = [f'<path d="M72.4 95.4Q74.6 92.6 77.4 93" fill="none" stroke="#050404" stroke-width="1.9" stroke-linecap="round"/>',
         f'<path d="M75 94.4C80.6 107.6 103.6 110.4 110.4 95.8C105.6 105.4 86.6 105.8 75 94.4Z" {INK.replace('".7"', '"1.3"')}/>']


def laugh(low, tongue):
    """An open mouth that hangs from a smile, down to low."""
    d = low - 97
    return [f'<path d="M74.4 97.2Q77.2 95.4 78.6 92.6M109.6 91.8Q111.8 93.6 114.6 93.6" fill="none" stroke="#050404" stroke-width="1.9" stroke-linecap="round"/>',
            f'<path d="M77.6 95.6C88 100 102 99.4 111.6 93.2C112.8 {97 + d * .72:.1f} 104 {low} 96.4 {low}C87.6 {low} 79.6 {97 + d * .6:.1f} 77.6 95.6Z" fill="#050404" stroke="#050404" stroke-width="1.6" stroke-linejoin="round"/>',
            f'<path d="M86 {97 + d * .74:.1f}Q91.4 {97 + d * (.74 - tongue):.1f} 96.4 {97 + d * .66:.1f}Q101.6 {97 + d * (.7 - tongue):.1f} 105.8 {97 + d * .7:.1f}Q102 {low - .8} 96.4 {low - .8}Q90 {low - .8} 86 {97 + d * .74:.1f}Z" fill="#F0483E"/>']


OPEN = eye((72, 81, 93, 74.8, 90.6), 1) + eye((99.8, 75.4, 117, 71.4, 85.4), 1)
SHUT = [arc(73.4, 80.4, 91, 76.4, 3.4, 2.3), arc(100.8, 75.6, 115.4, 73.2, 3, 2.3)]
TEARS = [f'<path d="M{x} {y}q-3 4.4 0 5.4q3 -1 0 -5.4Z" fill="#7CC4F8" stroke="#050404" stroke-width=".8" stroke-linejoin="round"/>' for x, y in ((70.2, 85), (118.6, 80))]
# One face for every pose, as lists of drawings in pixels of the drawing they were made on (BASE).
FACES = {
    "calm": BROWS + OPEN + NOSE + SMILE,
    "happy": BROWS + SHUT + NOSE + SMILE,
    "rest": BROWS + [arc(73, 77.4, 91, 74.6, -2.4, 2.3), arc(100.8, 73.4, 115.6, 71.4, -2.2, 2.3)] + NOSE + SMILE,
    "hello": BROWS + OPEN + NOSE + laugh(108, .1),
    "grin": BROWS + SHUT + NOSE + laugh(108, .1),
    "laugh": BROWS + SHUT + NOSE + laugh(115, .12),
    "chuckle": BROWS + OPEN + NOSE + laugh(114, .12) + TEARS,
    "cool": BROWS + ['<g transform="translate(2.5 4.5)">', *NOSE, '</g><g transform="translate(20 21.5) scale(.86)">', *SMILE, "</g>"],
    "peek": BROWS + eye((72, 81, 93, 74.8, 90.6), 1),
    "eyes": OPEN,
}
# What the sheet has there is taken out first, inside these outlines.
WHOLE = [(66, 71), (68, 58), (80, 53.6), (107, 54), (116, 62), (123, 74), (123, 88), (116, 100), (106, 112), (94, 117), (82, 111), (70, 98), (66, 86)]
WIDE = WHOLE[:7] + [(120, 103), (111, 117), (95, 122), (78, 115), (67, 104)] + WHOLE[12:]
CLEAR = {
    **dict.fromkeys(("hello", "grin", "laugh", "chuckle"), [WIDE]),
    "peek": [[(66, 71), (68, 58), (80, 53.6), (107, 54), (112, 64), (111, 74), (109, 88), (95, 93), (84, 95), (68, 90)]],
    "eyes": [[(69, 85), (71, 77), (94, 71), (96, 82), (93, 92), (84, 94), (75, 91)], [(97.5, 77), (99, 72), (118.5, 68.5), (120, 80), (114, 88), (104, 86)]],
}
BASE = (72, 81, 117, 71.4)  # where the lids begin and end in that pose


def placed(face):
    """The matrix that lays the face on a pose: lids from (x1, y1) to (x2, y2); mirrored if they run left."""
    x1, y1, x2, y2 = face[1:]
    side = 1 if x2 > x1 else -1
    u, v = complex(BASE[2] - BASE[0], BASE[3] - BASE[1]), complex((x2 - x1) * side, y2 - y1)
    t = v / u
    a, b, c, d = side * t.real, t.imag, -side * t.imag, t.real
    return a, b, c, d, x1 - a * BASE[0] - c * BASE[1], y1 - b * BASE[0] - d * BASE[1]


# A wing, from where it grows out of the back: nearly a hexagon, with round corners.
WING = [(0, -5), (20, -27), (33, -27), (48, -11), (42, 13), (24, 19), (0, 7)]


def winged(rgb, alpha, spec, scale):
    """Add the wing the sheet left out: the first one mirrored, on the same back, behind everything that is
    there. Where it is joined follows from the face, so it cannot float beside him, and what a prop covers
    stays covered. "wing" is how far it is raised, in degrees, and for a Charly who lies in the air also where
    it is joined; there it is the far wing, behind the first."""
    _, x1, y1, x2, y2 = spec["face"]
    raised, *joint = spec["wing"]
    tall = math.hypot(x2 - x1, y2 - y1) / 46
    side = (1 if x2 > x1 else -1) * (-1 if joint else 1)
    x, y = joint or ((x1 + x2) / 2 + side * 17.5 * tall, (y1 + y2) / 2 + 45 * tall)
    return add_wing(rgb, alpha, scale, raised, x, y, tall, side)


def add_wing(rgb, alpha, scale, raised, x, y, tall, side):
    turn = tall * complex(math.cos(math.radians(raised)), -math.sin(math.radians(raised)))
    img = Image.new("L", alpha.shape[::-1])
    ImageDraw.Draw(img).polygon([((x + side * p.real) * scale, (y + p.imag) * scale) for p in (complex(*q) * turn for q in WING)], fill=255)
    far = nd.distance_transform_edt(np.array(img) == 0) / scale
    line = 5.2 * tall ** .5
    # A sliver between a prop and its outline reads as a stain, not as a wing.
    parts, _ = nd.label(~alpha & (far <= 1.6))
    seen = np.bincount(parts.ravel()) >= 45 * (tall * scale) ** 2
    seen[0] = False
    if not seen.any():
        raise SystemExit("this pose hides its second wing: take \"wing\" out of crops.json")
    pale = seen[parts]
    new = ~alpha & (far <= 1.6 + line) & (nd.distance_transform_edt(~pale) <= (line + 2) * scale)
    rgb[new] = np.where(pale[new][:, None], BRAND[1], OUTLINE)
    return alpha | new


def shapes(rgb, alpha, speckle):
    """Trace an RGB image with a hard alpha into SVG path elements."""
    h, w = alpha.shape
    px = np.dstack([rgb, np.where(alpha, 255, 0)]).astype(np.uint8)
    config = vtracer.Config(color_precision=8, layer_difference=0, filter_speckle=speckle, path_precision=1, simplify=0.8)
    return re.findall(r"<path[^>]*/>", vtracer.convert_pixels(px.tobytes(), w, h, config))


def trace(name, spec):
    x0, y0, x1, y1 = spec["box"]
    scale = spec.get("scale", 4)
    src = Image.open(SHEETS / spec["sheet"]).convert("RGBA").crop((x0, y0, x1, y1))
    a0 = np.array(src)[..., 3] > 128
    # The colour under transparent pixels is arbitrary: spread the figure's own colour outwards first.
    idx = nd.distance_transform_edt(~a0, return_distances=False, return_indices=True)
    rgb0 = np.array(src)[..., :3][tuple(idx)]
    size = (src.width * scale, src.height * scale)
    rgb = np.array(Image.fromarray(rgb0).resize(size, Image.LANCZOS)).astype(float)
    alpha = np.array(src.getchannel("A").resize(size, Image.LANCZOS)) > 128
    lab, n = nd.label(alpha)
    if n:  # specks the sheet's own cut-out left behind
        area = nd.sum(alpha, lab, range(1, n + 1))
        cut = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])) if spec.get("alone") else []  # a neighbour on the sheet
        alpha = np.isin(lab, [i + 1 for i, s in enumerate(area) if s >= 12 * scale * scale and i + 1 not in cut])

    drawn = alpha
    if "wing" in spec:
        alpha = winged(rgb, alpha, spec, scale)
    for one in spec.get("behind", []):
        alpha = add_wing(rgb, alpha, scale, *one)

    smooth = np.dstack([nd.gaussian_filter(rgb[..., c], scale * 0.5) for c in range(3)])
    grad = sum(nd.gaussian_gradient_magnitude(rgb[..., c], scale * 0.5) for c in range(3))
    flat = alpha & (grad < 30 / scale) & (nd.distance_transform_edt(alpha) > scale)
    light = rgb @ (0.299, 0.587, 0.114)

    # The palette comes from flat areas only, so no blurred border colour gets into it.
    solid = flat & (smooth.max(-1) >= DARK)
    pts = smooth[solid]
    pts = pts[np.random.default_rng(0).choice(len(pts), min(len(pts), 40000), replace=False)]
    cent, lbl = kmeans2(pts, 24, minit="++", seed=0, iter=30)
    count = np.bincount(lbl, minlength=len(cent))
    pal, snap = [OUTLINE], spec.get("snap", SNAP)
    for i in np.argsort(-count):
        if count[i] < 0.0025 * len(pts):
            continue
        c = cent[i]
        if c[0] - c[2] > 120 and c[1] < 168:  # a shadow on the honey, which is drawn flat
            continue
        near = BRAND[np.argmin(((BRAND - c) ** 2).sum(1))]
        if np.sqrt(((near - c) ** 2).sum()) < (36 if (near == BRAND[0]).all() else SNAP):
            c = near
        if all(np.sqrt(((c - p) ** 2).sum()) > snap for p in pal):
            pal.append(c)
    pal = np.array(pal + [np.array(rgb_of(c)) for c in spec.get("add", [])], float)

    # A blurred border between two colours can look like a third. So flat areas are decided first, and
    # every other pixel takes the closest colour among the flat areas right beside it.
    dist = np.stack([((smooth - c) ** 2).sum(-1) for c in pal])
    dist[0] = np.where(smooth.max(-1) < DARK, 0, dist[0])
    sure = np.where(flat, dist.argmin(0), -1)
    away = np.stack([nd.distance_transform_edt(~cleaned(sure == i, 6 * scale * scale)) for i in range(len(pal))])
    index = np.where(away <= np.maximum(scale * 2.5, away.min(0) + 1), dist, np.inf).argmin(0)

    # Lines too thin to have a flat area: the nose, the ends of a smile, letters on a
    # screen. Closing fills a thin dark line, opening removes a thin light one; the difference
    # finds both, and half of its highest value is where the edge of a blurred line lies.
    ring = disc(scale * 1.5)
    for top, tones in ((nd.grey_closing(light, footprint=ring) - light, (OUTLINE,)),
                       (light - nd.grey_opening(light, footprint=ring), (BRAND[3], BRAND[0], GREY))):
        peak = nd.maximum_filter(top, footprint=ring)
        line = alpha & (peak > LINE) & (top > peak / 2) & (nd.distance_transform_edt(alpha) > scale)
        lab, _ = nd.label(line)
        for k, where in enumerate(nd.find_objects(lab), 1):
            where = tuple(slice(max(0, a.start - scale), a.stop + scale) for a in where)
            here = lab[where] == k
            mean = smooth[where][here][np.argsort(-top[where][here])][:scale * scale].mean(0)
            if here.sum() < 2 * scale * scale:
                continue
            if tones[0] is OUTLINE:
                tone = OUTLINE
                if mean[0] >= 215:  # not dark, only a deeper honey
                    continue
                if mean[0] > 110 and mean[0] - mean[2] < 60:  # a gap between two light shapes
                    tone = min(pal[1:], key=lambda c: ((c - mean) ** 2).sum())
            elif mean.min() > 85 and mean[0] - mean[2] > .08 * mean[0]:  # a gap through which a wing shows
                tone = BRAND[1]
            elif mean.min() > 150:
                tone = BRAND[3]
            elif mean[0] > 100 and mean[0] - mean[2] > 60:
                tone = BRAND[0]
            elif mean.min() > 85:
                tone = min([GREY, *pal[1:]], key=lambda c: ((c - mean) ** 2).sum())
            else:
                continue
            found = np.flatnonzero((pal == tone).all(1))
            if not len(found):
                pal, found = np.vstack([pal, tone]), [len(pal)]
            here = nd.gaussian_filter(here.astype(float), scale * 0.45) > 0.47
            index[where][here] = found[0]
    honey = np.flatnonzero((pal == BRAND[0]).all(1))
    for x0, y0, x1, y1, colour in spec.get("plain", []):  # an area the sheet left blotchy
        found = np.flatnonzero((np.abs(pal - rgb_of(colour)) < 1).all(1))
        if not len(found):
            pal, found = np.vstack([pal, rgb_of(colour)]), [len(pal)]
        here = np.s_[int(y0 * scale):int(y1 * scale), int(x0 * scale):int(x1 * scale)]
        part = smooth[here]
        pale = part.min(-1) > spec.get("pale", 195)
        same = pale if min(rgb_of(colour)) > 195 else ~pale & (part[..., 0] > 130)
        index[here][same & drawn[here]] = found[0]
    # The shared face replaces the drawn one: take that out first, and keep the thick outline.
    if "face" in spec:
        a, b, c, d, e, f = placed(spec["face"])
        img = Image.new("L", alpha.shape[::-1])
        for part in CLEAR.get(spec["face"][0], [WHOLE]):
            ImageDraw.Draw(img).polygon([((a * x + c * y + e) * scale, (b * x + d * y + f) * scale) for x, y in part], fill=255)
        box = np.array(img) > 0
        outline = nd.binary_opening(index == 0, disc(scale * 1.9))
        lab, _ = nd.label(outline)
        outline &= ~np.isin(lab, np.setdiff1d(lab[box], lab[~box]))
        index[box & ~outline] = honey[0]
    img = pal[index]

    # The outline and the lines between fingers are blacker than the limbs: again thin dark lines,
    # this time with everything lighter than a limb taken as equally light.
    dark = index == 0
    tone = nd.gaussian_filter(np.where(alpha, np.minimum(light, 60), 60), scale * 0.5)
    dip = nd.grey_closing(tone, footprint=disc(scale * spec.get("outline", 3.5))) - tone
    lines = nd.binary_propagation(dark & (dip > 16), mask=dark & (dip > 9))
    lines = nd.gaussian_filter(lines.astype(float), scale * 0.5) > 0.5
    limb = nd.binary_opening(dark & ~lines, disc(scale * 1.4))
    lab, n = nd.label(limb)
    limb = np.isin(lab, 1 + np.flatnonzero(nd.mean(light, lab, range(1, n + 1)) > 17)) if n else limb
    limb = cleaned(limb, spec.get("limb", 0) * scale * scale)  # where two outlines meet is no limb
    lines = dark & ~limb
    for x0, y0, x1, y1 in spec.get("black", []):
        limb[int(y0 * scale):int(y1 * scale), int(x0 * scale):int(x1 * scale)] = False
    lines = dark & ~limb
    img[limb] = BRAND[2]
    img[dark & ~cleaned(dark & ~lines, ISLAND * scale * scale) & ~lines] = OUTLINE

    paths = []
    if spec.get("edge", True):
        r = max(3, round(size[0] / 55))
        pad_rgb = np.zeros_like(img) + 255
        edge = nd.gaussian_filter(nd.distance_transform_edt(~alpha), scale) <= r
        paths += [re.sub(r'fill="[^"]*"', f'fill="{EDGE}"', p) for p in shapes(pad_rgb, edge, 20)]
    paths += shapes(img, alpha, max(4, scale * 2))
    for colour, wide, line, *fill in spec.get("strokes", []):
        paths.append(f'<path d="{line}" transform="scale({scale})" fill="{(fill or ["none"])[0]}" stroke="{colour}" stroke-width="{wide}" stroke-linecap="round"/>')
    if "face" in spec:
        a, b, c, d, e, f = (v * scale for v in placed(spec["face"]))
        paths.append(f'<g transform="matrix({a:.3f} {b:.3f} {c:.3f} {d:.3f} {e:.1f} {f:.1f})">' + "".join(FACES[spec["face"][0]]) + "</g>")
    if spec.get("ink"):  # lettering takes the colour of the text around it
        paths = [re.sub(r'fill="#([0-9A-Fa-f]{6})"', lambda m: 'fill="currentColor"' if max(bytes.fromhex(m[1])) < 80 else m[0], p) for p in paths]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size[0]} {size[1]}">' + "".join(paths) + "</svg>\n"
    (OUT / f"{name}.svg").write_text(svg)
    return f"{name}: {len(pal)} colours, {len(paths)} shapes, {len(svg) // 1024} kB"


if __name__ == "__main__":
    crops = json.loads((SHEETS / "crops.json").read_text())
    names = sys.argv[1:] or list(crops)
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(trace, names, [crops[n] for n in names]):
            print(line)
