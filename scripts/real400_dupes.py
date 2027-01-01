"""Find photos that match v2's data or the earlier 800, even as a different crop.

Each picture becomes a tiny 9x8 brightness pattern (a "difference hash" of 64 yes/no bits). Crops are
caught by also hashing many windows of each picture, and by checking mirror images.
"""
from concurrent.futures import ThreadPoolExecutor

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from PIL import Image

N = 72   # working size


def windows():
    """Crop positions to try: many sizes, each slid across the picture in small steps."""
    out = [(0, 0, 1.0, 1.0)]
    shapes = [(k, k) for k in (.93, .86, .79, .72, .65, .58, .51)]
    shapes += [(1, .8), (.8, 1), (1, .62), (.62, 1), (.9, .7), (.7, .9)]
    for w, h in shapes:
        nx, ny = (int(np.ceil((1 - k) / (.075 * k))) + 1 for k in (w, h))
        out += [((1 - w) * a / max(1, nx - 1), (1 - h) * b / max(1, ny - 1), w, h) for a in range(nx) for b in range(ny)]
    return out


WINDOWS = windows()


def small(path):
    with Image.open(path) as im:
        im.draft("L", (N * 2, N * 2))
        return np.asarray(im.convert("L").resize((N, N), Image.Resampling.BOX), dtype=np.float32)


def hashes(pics, boxes):
    """pics: (count, N, N). Returns packed 64-bit hashes, shape (count, boxes)."""
    total = np.pad(pics, ((0, 0), (1, 0), (1, 0))).cumsum(1).cumsum(2)
    out = np.empty((len(pics), len(boxes)), dtype=np.uint64)
    weights = (1 << np.arange(64, dtype=np.uint64))
    for b, (x, y, w, h) in enumerate(boxes):
        xs = np.round((x + w * np.arange(10) / 9) * N).astype(int)
        ys = np.round((y + h * np.arange(9) / 8) * N).astype(int)
        cells = total[:, ys][:, :, xs]
        area = np.diff(xs)[None, :] * np.diff(ys)[:, None]
        mean = np.diff(np.diff(cells, axis=1), axis=2) / area
        out[:, b] = ((mean[:, :, 1:] > mean[:, :, :-1]).reshape(len(pics), 64) * weights).sum(1)
    return out


def patch(total, box, m=24):
    """Average brightness on an m x m grid inside each box. box: (count, 4); total: (count, N+1, N+1)."""
    lines = np.arange(m + 1) / m
    xs = np.clip((box[:, :1] + box[:, 2:3] * lines) * N, 0, N)
    ys = np.clip((box[:, 1:2] + box[:, 3:4] * lines) * N, 0, N)
    x0, y0 = np.minimum(xs.astype(int), N - 1), np.minimum(ys.astype(int), N - 1)
    fx, fy = (xs - x0)[:, None, :], (ys - y0)[:, :, None]
    c = np.arange(len(box))[:, None, None]
    a, b = y0[:, :, None], x0[:, None, :]
    v = ((1 - fy) * ((1 - fx) * total[c, a, b] + fx * total[c, a, b + 1])
         + fy * ((1 - fx) * total[c, a + 1, b] + fx * total[c, a + 1, b + 1]))
    p = np.diff(np.diff(v, axis=1), axis=2).reshape(len(box), -1)
    p = p - p.mean(1, keepdims=True)
    return p / (np.linalg.norm(p, axis=1, keepdims=True) + 1e-6)


def table(pics):
    return np.pad(pics.astype(np.float64), ((0, 0), (1, 0), (1, 0))).cumsum(1).cumsum(2)


MOVES = np.array([[a, b, c, d] for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for d in (-1, 0, 1)
                  if (a or b or c or d) and abs(a) + abs(b) + abs(c) + abs(d) <= 2])


def align(big, target, boxes):
    """Slide and stretch each box over its big picture until it matches the target best (1.0 = identical)."""
    score = (patch(big, boxes) * target).sum(1)
    for step in (.05, .025, .0125, .006):
        for _ in range(2):
            tries = (boxes[:, None] + MOVES[None] * step).reshape(-1, 4)
            tries[:, 2:] = np.clip(tries[:, 2:], .3, 1)
            tries[:, :2] = np.clip(tries[:, :2], 0, 1 - tries[:, 2:])
            n = len(MOVES)
            got = (patch(np.repeat(big, n, 0), tries) * np.repeat(target, n, 0)).sum(1).reshape(-1, n)
            k = got.argmax(1)
            row = np.arange(len(boxes))
            better = got[row, k] > score
            boxes = np.where(better[:, None], tries.reshape(-1, n, 4)[row, k], boxes)
            score = np.maximum(score, got[row, k])
    return score


def nearest(new, old, old_hashes, shortlist=60):
    """For every new picture: match score with its closest old picture (1.0 = same photo), and which one."""
    best, who = np.zeros(len(new)), np.zeros(len(new), int)
    win, whole = np.array(WINDOWS, float), np.array([[0, 0, 1, 1.]])
    old_tables = table(old)

    def one(i):
        for mine in (new[i:i + 1], new[i:i + 1, :, ::-1]):              # as it is, and mirrored
            mt = table(mine)
            inside = np.bitwise_count(hashes(mine, WINDOWS[:1])[0, 0] ^ old_hashes)
            around = np.bitwise_count(hashes(mine, WINDOWS)[0][None] ^ old_hashes[:, :1])
            for bits, new_in_old in ((inside, True), (around, False)):
                pick = np.argpartition(bits.min(1), shortlist)[:shortlist]
                boxes = win[bits[pick].argmin(1)]
                n = len(pick)
                if new_in_old:
                    score = align(old_tables[pick], np.repeat(patch(mt, whole), n, 0), boxes)
                else:
                    score = align(np.repeat(mt, n, 0), patch(old_tables[pick], np.repeat(whole, n, 0)), boxes)
                j = int(score.argmax())
                if score[j] > best[i]:
                    best[i], who[i] = score[j], pick[j]

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(one, range(len(new))))
    return best, who
