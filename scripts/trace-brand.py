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
SNAP = 26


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

    # The palette comes from flat areas only, so no blurred border colour gets into it.
    smooth = np.dstack([nd.gaussian_filter(rgb[..., c], scale * 0.6) for c in range(3)])
    grad = sum(nd.gaussian_gradient_magnitude(rgb[..., c], scale * 0.6) for c in range(3))
    flat = alpha & (grad < 24 / scale)
    pts = smooth[flat]
    pts = pts[np.random.default_rng(0).choice(len(pts), min(len(pts), 40000), replace=False)]
    cent, lbl = kmeans2(pts, 24, minit="++", seed=0, iter=30)
    count = np.bincount(lbl, minlength=len(cent))
    pal, snap = [], spec.get("snap", SNAP)
    for i in np.argsort(-count):
        if count[i] < 0.0025 * len(pts):
            continue
        c = cent[i]
        near = BRAND[np.argmin(((BRAND - c) ** 2).sum(1))]
        if np.sqrt(((near - c) ** 2).sum()) < snap:
            c = near
        if all(np.sqrt(((c - p) ** 2).sum()) > snap for p in pal):
            pal.append(c)
    pal = np.array(pal)
    near = np.argmin(((smooth[..., None, :] - pal) ** 2).sum(-1), axis=-1)
    # Majority vote: a one-pixel fringe between two areas joins one of them.
    k = max(3, scale + 1)
    votes = np.stack([nd.uniform_filter((near == i).astype(float), k) for i in range(len(pal))])
    area = np.argmax(votes, axis=0)
    # A blurred border between two colours can match a third. So a colour that is not one of Charly's
    # own counts only beside a solid area of it. Thin lines and the corners of the wings stay as drawn.
    for i, c in enumerate(pal):
        if c.max() < 60 or (BRAND == c).all(1).any():
            continue
        core = nd.distance_transform_edt(area == i) > scale * 1.5
        votes[i][nd.distance_transform_edt(~core) > scale * 2.5] = -1
    img = pal[np.argmax(votes, axis=0)]

    paths = []
    if spec.get("edge", True):
        r = max(3, round(size[0] / 55))
        pad_rgb = np.zeros_like(img) + 255
        edge = nd.gaussian_filter(nd.distance_transform_edt(~alpha), scale) <= r
        paths += [re.sub(r'fill="[^"]*"', f'fill="{EDGE}"', p) for p in shapes(pad_rgb, edge, 20)]
    paths += shapes(img, alpha, max(4, scale * 2))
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
