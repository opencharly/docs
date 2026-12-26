"""Trace the supplied brand sheets (assets/brand/*.png) into public/brand/*.svg.

assets/brand/crops.json is the one list of what is traced. Each crop is enlarged, reduced to the
flat colours it is drawn in, and traced. Under the figure lies its own outline, widened and filled
with the page cream: the sticker edge that keeps Charly's dark lines visible on a dark page.

    python3 -m venv /tmp/v && /tmp/v/bin/pip install vtracer==1.1.0 numpy==2.5.5 scipy==1.18.1 pillow==13.0.0
    /tmp/v/bin/python scripts/trace-brand.py [name ...]

scripts/check-brand.mjs compares every result with its crop.
"""
import json, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import vtracer
from PIL import Image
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


def brow(spec, scale):
    """Draw the far eyebrow, which the small sheets run into the outline: left end, top, right end, underside."""
    x1, y1, xt, yt, x2, y2, under = (v * scale for v in spec)
    return (f'<path d="M{x1:.1f} {y1:.1f}Q{x1 + scale * .6:.1f} {yt:.1f} {xt:.1f} {yt:.1f}Q{(xt + x2) / 2:.1f} {yt + scale * .4:.1f} {x2:.1f} {y2:.1f}'
            f'Q{(x1 + x2) / 2:.1f} {2 * under - (y1 + y2) / 2:.1f} {x1:.1f} {y1:.1f}Z" fill="#050404" stroke="#050404" stroke-width="{scale * .5}" stroke-linejoin="round"/>')


def nose(spec, scale):
    x1, y1, xt, yt, x2, y2 = (v * scale for v in spec)
    return brush(x1, y1, x2, y2, (y1 + y2) / 2 - yt, scale * .95)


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
        alpha = np.isin(lab, [i + 1 for i, s in enumerate(area) if s >= 12 * scale * scale])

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
    pal = np.array(pal)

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
    if "honey" in spec:  # an area to leave plain: what it holds is drawn as strokes
        x0, y0, x1, y1 = (int(v * scale) for v in spec["honey"])
        index[y0:y1, x0:x1][smooth[y0:y1, x0:x1, 0] > 130] = honey[0]
    # What is drawn anew replaces the traced one: take that out first, and keep the thick outline.
    boxes = [(x1 - 3, min(y1, y2) - 2.4, x2 + 4, low + 1) for x1, y1, x2, y2, low in spec.get("eyes", [])]
    if "brow" in spec:
        x1, y1, xt, yt, x2, y2, _ = spec["brow"]
        boxes.append((x1 - 1.5, yt - 1, x2 + 1, max(y1, y2) + 1))
    if "nose" in spec:
        x1, y1, xt, yt, x2, y2 = spec["nose"]
        boxes.append((x1 - 2, yt - 1.5, x2 + 2, max(y1, y2) + 1.8))
    for left, top, right, bottom in boxes:
        box = np.zeros_like(alpha)
        box[int(top * scale):int(bottom * scale), int(left * scale):int(right * scale)] = True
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
    if "brow" in spec:
        paths.append(brow(spec["brow"], scale))
    if "nose" in spec:
        paths.append(nose(spec["nose"], scale))
    for one in spec.get("eyes", []):
        paths += eye(one, scale)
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
