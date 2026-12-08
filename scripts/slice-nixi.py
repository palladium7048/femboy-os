#!/usr/bin/env python3
"""Cut Nixi's sticker sheet into individual transparent PNGs.

Needs Pillow, numpy and scipy (development only; the outputs are committed):
    python3 -m venv /tmp/v && /tmp/v/bin/pip install pillow numpy scipy
    /tmp/v/bin/python scripts/slice-nixi.py "Lilac Star Anime Sticker Sheet.png" assets/nixi
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

BIG = 6000       # pixels: a whole sticker, not a sparkle
SYMBOL = 120     # pixels: smallest accessory worth keeping
REACH = 36       # px: symbols this close to a sticker belong to it
FACE_ROW = 410   # stickers whose top is below this are bust-up expressions


def components(image):
    arr = np.array(image.convert("RGBA"))
    mask = arr[:, :, 3] > 128
    lab, count = ndi.label(mask, structure=np.ones((3, 3)))
    boxes = ndi.find_objects(lab)
    areas = ndi.sum(mask, lab, range(1, count + 1))
    return arr, lab, boxes, areas


def alpha_area(img):
    return int((np.array(img)[:, :, 3] > 128).sum())


def cut(arr, lab, ids, pad=4):
    """Crop the union of the given components, keeping only their pixels."""
    boxes = ndi.find_objects(lab)
    y0 = min(boxes[i - 1][0].start for i in ids)
    y1 = max(boxes[i - 1][0].stop for i in ids)
    x0 = min(boxes[i - 1][1].start for i in ids)
    x1 = max(boxes[i - 1][1].stop for i in ids)
    keep = np.isin(lab[y0:y1, x0:x1], list(ids))
    crop = arr[y0:y1, x0:x1].copy()
    crop[~keep, 3] = 0
    out = Image.fromarray(crop)
    canvas = Image.new("RGBA", (out.width + 2 * pad, out.height + 2 * pad), (0, 0, 0, 0))
    canvas.alpha_composite(out, (pad, pad))
    return canvas, (x0, y0)


def main(sheet, out):
    out = Path(out)
    (out / "poses").mkdir(parents=True, exist_ok=True)
    (out / "faces").mkdir(parents=True, exist_ok=True)
    arr, lab, boxes, areas = components(Image.open(sheet))
    big = [i + 1 for i, a in enumerate(areas) if a > BIG]
    small = [i + 1 for i, a in enumerate(areas) if SYMBOL < a <= BIG]
    groups = {}
    for i in big:
        groups[i] = {i}
    for s in small:
        sy, sx = boxes[s - 1]
        best, best_gap = None, REACH
        for i in big:
            by, bx = boxes[i - 1]
            dx = max(bx.start - sx.stop, sx.start - bx.stop, 0)
            dy = max(by.start - sy.stop, sy.start - by.stop, 0)
            gap = max(dx, dy)
            if gap < best_gap:
                best, best_gap = i, gap
        if best:
            groups[best].add(s)
    poses, faces = [], []
    for i in big:
        img, (x, y) = cut(arr, lab, groups[i])
        (faces if y >= FACE_ROW else poses).append((x, y, img))
    # Stickers whose outlines touch come out as one blob; skip those instead of
    # shipping a half-cut character.
    rows = {0: [], 1: []}
    for x, y, img in faces:
        if img.height > 230 or alpha_area(img) < 3000:
            continue
        rows[0 if y < 495 else 1].append((x, img))
    expanded_poses = [(x, img) for x, y, img in poses if img.width < 300 and img.height > 180
                      and alpha_area(img) > 6000 and img.height / img.width > 0.55]
    index = 0
    for row in (0, 1):
        for x, img in sorted(rows[row], key=lambda t: t[0]):
            index += 1
            img.save(out / "faces" / f"face-{index:02d}.png")
    for index, (x, img) in enumerate(sorted(expanded_poses, key=lambda t: t[0]), 1):
        img.save(out / "poses" / f"pose-{index:02d}.png")
    print(f"{len(expanded_poses)} poses, {sum(len(v) for v in rows.values())} faces -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
