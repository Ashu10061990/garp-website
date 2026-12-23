#!/usr/bin/env python3
"""Prepares an event's photographs for the gallery (docs/EDITING.md, "Professional events").

    python3 tools/event_photos.py 2027-01-15-gst-training ~/Downloads/photo1.jpg ~/Downloads/photo2.jpg

Writes public/photos/events/<event>-1.jpg, -2.jpg ... turned the right way up, at most 1600 px, and WITHOUT the hidden
details a phone adds (the place, the time, the phone), because this repository and the website are public. Prints the
lines for the event's file. Needs Pillow (python3 -m pip install Pillow); the site's build does not.
"""
import pathlib
import re
import sys

OUT = pathlib.Path(__file__).resolve().parent.parent / "public" / "photos" / "events"


def main():
    if len(sys.argv) < 3 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+", sys.argv[1]):
        raise SystemExit(__doc__)
    try:
        from PIL import Image, ImageOps
    except ImportError:
        raise SystemExit("Pillow is needed: python3 -m pip install Pillow")
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for src in sys.argv[2:]:
        n += 1
        while (OUT / f"{sys.argv[1]}-{n}.jpg").exists():     # never overwrite: browsers keep a photo for 30 days
            n += 1
        im = ImageOps.exif_transpose(Image.open(pathlib.Path(src).expanduser())).convert("RGB")
        im.thumbnail((1600, 1600))
        clean = Image.new("RGB", im.size)
        clean.paste(im)
        clean.save(OUT / f"{sys.argv[1]}-{n}.jpg", quality=80, optimize=True, progressive=True)
        print(f"- {sys.argv[1]}-{n}.jpg: What the photograph shows")


if __name__ == "__main__":
    main()
