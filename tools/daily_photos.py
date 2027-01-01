#!/usr/bin/env python3
"""Turns a folder of photos into the home screen's photo of the day (LG and Samsung builds).

    python3 tools/daily_photos.py ~/Pictures/Wallpapers             # picks, crops and darkens them
    python3 tools/daily_photos.py ~/Pictures/Wallpapers --dry-run   # only says which it would take and why not

Keeps the landscape photos that fill a 1920 x 1080 screen and are sharp; leaves the folder itself as it is. The copies
go to web/icons/daily-N.jpg and their number to web/daily.js, both out of git: they're yours. They carry no EXIF, so
no place or date. Then build as usual. Needs Pillow (pip install pillow).
"""
import argparse
import glob
import hashlib
import os

from PIL import Image, ImageFilter, ImageOps, ImageStat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, 'web', 'icons')
W, H = 1920, 1080
SHARP = 400.0   # the sharpest of 48 tiles, by edge variance: sharp photos measured 1500-4300, a blurred one 115


def sharpness(im):
    edges = im.convert('L').filter(ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), 1, 128))
    return max(ImageStat.Stat(edges.crop((x, y, x + 240, y + 180))).var[0]
               for x in range(0, W, 240) for y in range(0, H, 180))


def darken(im):
    """The shade that keeps the clock readable, baked in so the TV has no see-through layer to draw."""
    shade = Image.new('L', (1, H))
    for y in range(H):
        t = y / H
        a = .42 - .08 * t / .45 if t < .45 else .34 + .24 * (t - .45) / .55
        shade.putpixel((0, y), int(a * 255))
    im.paste(Image.new('RGB', (W, H), (16, 12, 8)), (0, 0), shade.resize((W, H)))
    return im


def main():
    p = argparse.ArgumentParser()
    p.add_argument('folder')
    p.add_argument('--max', type=int, default=60, help='photos to keep at most (about 0.4 MB each)')
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    taken, seen = [], set()
    for path in sorted(glob.glob(os.path.join(os.path.expanduser(a.folder), '**', '*'), recursive=True)):
        if not path.lower().endswith(('.jpg', '.jpeg', '.png')):
            continue
        name = os.path.basename(path)
        with open(path, 'rb') as f:
            digest = hashlib.sha256(f.read()).digest()
        try:
            with Image.open(path) as raw:
                im = ImageOps.exif_transpose(raw).convert('RGB')
        except Exception as e:
            print('skip  %s: unreadable (%s)' % (name, e))
            continue
        why = ('the same photo again' if digest in seen else 'portrait' if im.width <= im.height else
               'too small (%dx%d)' % im.size if im.width < W or im.height < H else '')
        seen.add(digest)
        if not why:
            im = ImageOps.fit(im, (W, H), Image.LANCZOS, centering=(.5, .4))
            s = sharpness(im)
            why = 'blurred (%.0f)' % s if s < SHARP else ''
        if why:
            print('skip  %s: %s' % (name, why))
        else:
            print('take  %s (%.0f)' % (name, s))
            taken.append(path)
    if len(taken) > a.max:   # spread over the whole folder, not only its first ones
        taken = [taken[i * len(taken) // a.max] for i in range(a.max)]
    print('%d photos' % len(taken))
    if a.dry_run or not taken:
        return
    for old in glob.glob(os.path.join(ICONS, 'daily-*.jpg')):
        os.remove(old)
    for i, path in enumerate(taken):
        with Image.open(path) as raw:
            im = ImageOps.exif_transpose(raw).convert('RGB')
        darken(ImageOps.fit(im, (W, H), Image.LANCZOS, centering=(.5, .4))).save(
            os.path.join(ICONS, 'daily-%d.jpg' % i), quality=84, optimize=True)
    with open(os.path.join(ROOT, 'web', 'daily.js'), 'w') as f:
        f.write('window.DAILY = %d;\n' % len(taken))


if __name__ == '__main__':
    main()
