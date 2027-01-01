"""Draw numbered contact sheets. Every candidate list is in a fixed random order (seed 400)."""
import json
import random
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CAND = Path(__file__).resolve().parent.parent / "photos_real400" / "_candidates"
FONT = ImageFont.load_default(13)


def pool(names=("taco", "roi", "real", "web")):
    rows = []
    for n in names:
        p = CAND / f"{n}.jsonl"
        if p.exists():
            part = [json.loads(line) for line in open(p)]
            random.Random(400).shuffle(part)
            rows += part
    return rows


def sheet(cells, dest, cols=10, size=150, lines=2):
    """cells: list of (path, caption)."""
    h = size + 4 + 15 * lines
    out = Image.new("RGB", (cols * (size + 6), -(-len(cells) // cols) * h), "white")
    draw = ImageDraw.Draw(out)

    def load(c):
        with Image.open(c[0]) as im:
            im.draft("RGB", (size * 2, size * 2))
            im = im.convert("RGB")
            im.thumbnail((size, size))
            return im
    with ThreadPoolExecutor(12) as ex:
        for i, im in enumerate(ex.map(load, cells)):
            x, y = i % cols * (size + 6), i // cols * h
            out.paste(im, (x, y))
            for k, line in enumerate(textwrap.wrap(cells[i][1], size // 7)[:lines]):
                draw.text((x, y + size + 2 + 14 * k), line, fill="black", font=FONT)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest)
