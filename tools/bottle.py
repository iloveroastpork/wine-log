#!/usr/bin/env python3
"""Cut a bottle out of its front photo and pick its page colours.

  pip install "rembg[cpu]" pillow numpy scipy
  python3 tools/bottle.py <id> [<id> ...]        cut out, pick colours, save both
  python3 tools/bottle.py --mask m.png <id>      use a mask made or fixed by hand (white = bottle)
  python3 tools/bottle.py --colours <id>         pick the colours again, keep the cut-out

Writes img/<id>-cut.webp and, in wines.json, "cut", "crop" (sides where the photo cuts the bottle off)
and "shades" (six colours: base, light, second, accent, dark, pop). The photo itself is never changed.
Any of the six can be edited by hand afterwards.
"""
import argparse, colorsys, json, pathlib
import numpy as np
from PIL import Image, ImageFilter, ImageOps
from scipy import ndimage as nd

ROOT = pathlib.Path(__file__).resolve().parent.parent


def find_mask(photo):
    from rembg import new_session, remove
    return remove(photo, session=new_session("birefnet-general"), only_mask=True)


def fade(im, crop):
    """Where the photo cuts the bottle off, let that end melt away instead of stopping dead."""
    a = np.asarray(im.getchannel("A")).astype(float)
    n = max(2, round(len(a) * .09))
    ramp = np.linspace(0, 1, n) ** 1.3
    if "top" in crop:
        a[:n] *= ramp[:, None]
    if "bottom" in crop:
        a[-n:] *= ramp[::-1, None]
    im.putalpha(Image.fromarray(a.astype("uint8")))
    return im


def cut_out(photo, mask, path, crop=None):
    m = np.array(mask.convert("L").resize(photo.size)) > 127
    lab, n = nd.label(nd.binary_opening(m, iterations=3))
    if not n:
        raise SystemExit("No bottle found in the mask")
    m = lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1))))      # the largest piece only
    m = nd.binary_fill_holes(m)
    m = nd.binary_erosion(m, iterations=2, border_value=1)               # drop the rim of old background
    soft = Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.3))
    h, w = m.shape
    ys, xs = np.where(m)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    width = x1 - x0
    found = [s for s, on in (("top", m[:6].any(0).sum() > .12 * width), ("bottom", m[-6:].any(0).sum() > .3 * width),
                             ("left", m[:, :4].any(1).sum() > .12 * h), ("right", m[:, -4:].any(1).sum() > .12 * h)) if on]
    crop = found if crop is None else crop.split()
    out = photo.copy()
    out.putalpha(soft)
    out = fade(out.crop((x0, y0, x1, y1)), crop)
    out.thumbnail((760, 1200), Image.LANCZOS)
    out.save(path, quality=84, alpha_quality=90, method=6)
    return " ".join(crop)


def lum(c):
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return float(c @ [.2126, .7152, .0722])


def tone(rgb, sat, low, high):
    """Same hue, at least this colourful, and between two brightness levels."""
    h, l, s = colorsys.rgb_to_hls(*rgb)
    s = max(s, sat) if sat else s
    for l in np.linspace(.02, .98, 193):
        c = np.array(colorsys.hls_to_rgb(h, l, s))
        if lum(c) >= (low + high) / 2:
            break
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)


def pick(cut):
    """The label's own hues, strongest first. Paper, glass and warm room light are mostly tan, so tan counts for less."""
    a = np.array(cut.convert("RGBA").resize((220, max(20, 220 * cut.height // cut.width)))).reshape(-1, 4) / 255
    a = a[a[:, 3] > .95][:, :3]
    hls = np.array([colorsys.rgb_to_hls(*c) for c in a])
    chroma = a.max(1) - a.min(1)
    ok = (chroma > .09) & (hls[:, 1] > .10) & (hls[:, 1] < .93)
    tan = (hls[:, 0] > .055) & (hls[:, 0] < .165) & (chroma < .55)
    weight = np.where(ok, chroma ** 1.6, 0) * np.where(tan, .12, 1)
    bins = 48
    hist = np.bincount((hls[:, 0] * bins).astype(int) % bins, weights=weight, minlength=bins)
    hist = nd.convolve1d(hist, [1, 2, 3, 2, 1], mode="wrap")
    found = []
    for b in np.argsort(-hist):                                           # up to three clearly different hues
        if len(found) < 3 and hist[b] > .03 * hist.max() and all(min(abs(b - f), bins - abs(b - f)) >= 5 for f in found):
            found.append(int(b))
    if hist.max() < .5:                                                   # a colourless label: warm paper and wine
        found = [47, 6]

    def colour(b):
        d = np.abs(hls[:, 0] * bins - b - .5)
        near = np.minimum(d, bins - d) < 1.8
        w = weight * near
        return (a * w[:, None]).sum(0) / w.sum() if w.sum() else np.array(colorsys.hls_to_rgb((b + .5) / bins, .45, .5))

    P = colour(found[0])
    h = colorsys.rgb_to_hls(*P)[0]
    A = colour(found[1]) if len(found) > 1 else np.array(colorsys.hls_to_rgb((h + .11) % 1, .5, .5))
    T = colour(found[2]) if len(found) > 2 else np.array(colorsys.hls_to_rgb((h - .08) % 1, .5, .4))
    return [tone(T, .24, .17, .23), tone(P, .42, .25, .30), tone(A, .30, .12, .17),
            tone(A, .62, .22, .28), tone(P, .45, .015, .04), tone(P, .72, .11, .17)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--mask")
    ap.add_argument("--crop", help='override the cut-off sides, e.g. "top bottom"')
    ap.add_argument("--colours", action="store_true")
    o = ap.parse_args()
    book = ROOT / "wines.json"
    for i in o.ids:
        data = json.loads(book.read_text(encoding="utf-8"))
        w = next((x for x in data if x["id"] == i), None)
        if not w or not w.get("front"):
            raise SystemExit(f"{i}: no entry with a front photo")
        path = ROOT / "img" / f"{i}-cut.webp"
        if not o.colours:
            photo = ImageOps.exif_transpose(Image.open(ROOT / w["front"])).convert("RGB")
            w["crop"] = cut_out(photo, Image.open(o.mask) if o.mask else find_mask(photo), path, o.crop)
            w["cut"] = f"img/{path.name}"
        w["shades"] = pick(Image.open(path))
        book.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(i, w.get("crop"), w["shades"])


if __name__ == "__main__":
    main()
