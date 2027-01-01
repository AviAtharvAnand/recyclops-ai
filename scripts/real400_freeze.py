"""Apply the review, mark the clean photos and freeze the real-life test set. Meant to run once, before any test.

  .venv/bin/python scripts/real400_freeze.py          remove the rejected photos, add clean_photo, save the fingerprints
  .venv/bin/python scripts/real400_freeze.py verify   check that no photo or label has changed since the freeze
"""
import collections
import csv
import hashlib
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PHOTOS, OUT = REPO / "photos_real400", REPO / "results" / "real400"
LABELS, REJECTED, FROZEN = OUT / "labels.csv", OUT / "rejected.csv", OUT / "frozen_sha256.csv"
BINS = ("recycling", "compost", "landfill", "hazardous")
EXPECTED = {"recycling": 84, "compost": 88, "landfill": 83, "hazardous": 94}

REJECT = ("R054 R079 L037 L041 L071 L077 C016 C017 C024 C030 C032 C046 C047 C048 C049 C051 C054 C056").split()
REASON = "unclear item or label, removed in review before testing"

# clean_photo = 1: the item looks full, new or clean, or is neatly posed, like a shop or product photo.
# clean_photo = 0: it looks used up, dirty, crushed, torn, broken or thrown away, or the scene is messy.
# Claude Code decided this by looking at each photo, before v2 or Claude was tested on any of them.
CLEAN = (
    "R019 R028 R055 R067 R068 R069 R070 R071 R075 "
    "C009 C015 C019 C020 C021 C023 C025 C026 C028 C029 C031 C038 C055 C057 C059 C060 C061 C062 C063 C065 C066 C067 C068 "
    "L035 L082 L087").split() + [f"L{n:03d}" for n in range(3, 33)]
NOT_CLEAN_H = {16, 31, 40, 42, 50, 68, 77, 82, 86, 87, 89, 92, 93}
CLEAN += [f"H{n:03d}" for n in range(1, 95) if n not in NOT_CLEAN_H]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def freeze():
    if FROZEN.exists():
        sys.exit("Already frozen. Nothing was changed.")
    rows = read(LABELS)
    ids = {r["id"] for r in rows}
    assert len(rows) == 367 and len(set(REJECT)) == 18 and set(REJECT) <= ids
    assert len(set(CLEAN)) == len(CLEAN) and set(CLEAN) <= ids - set(REJECT)
    keep = [r for r in rows if r["id"] not in REJECT]
    gone = [r for r in rows if r["id"] in REJECT]
    assert dict(collections.Counter(r["bin"] for r in keep)) == EXPECTED, "the count is different"
    for r in keep:
        r["clean_photo"] = int(r["id"] in CLEAN)
        r["review"] = "kept, not checked one by one by a person"
    (PHOTOS / "_rejected").mkdir(exist_ok=True)
    for r in gone:
        shutil.move(PHOTOS / r["file"], PHOTOS / "_rejected" / f"{r['id']}.jpg")
        r["file"] = f"_rejected/{r['id']}.jpg"
        r["review"] = "rejected"
        r["reason"] = REASON
    write(LABELS, keep)
    write(REJECTED, gone)
    write(FROZEN, [{"file": r["file"], "sha256": sha(PHOTOS / r["file"])} for r in keep]
          + [{"file": "labels.csv", "sha256": sha(LABELS)}])
    verify()


def verify():
    frozen = {r["file"]: r["sha256"] for r in read(FROZEN)}
    rows = read(LABELS)
    assert frozen.pop("labels.csv") == sha(LABELS), "labels.csv has changed since the freeze"
    on_disk = {p.relative_to(PHOTOS).as_posix() for b in BINS for p in (PHOTOS / b).iterdir()}
    assert set(frozen) == on_disk == {r["file"] for r in rows}, "the list and the folders do not match"
    assert dict(collections.Counter(r["bin"] for r in rows)) == EXPECTED
    changed = [f for f, s in frozen.items() if sha(PHOTOS / f) != s]
    assert not changed, f"changed photos: {changed}"
    assert len(set(frozen.values())) == len(frozen), "two photos are identical"
    print(f"frozen set OK: {len(rows)} photos, labels unchanged")
    return rows


if __name__ == "__main__":
    rows = verify() if sys.argv[1:] == ["verify"] else freeze() or read(LABELS)
    for b in BINS:
        part = [r for r in rows if r["bin"] == b]
        print(f"{b}: {len(part)} photos, {sum(r['clean_photo'] == '1' for r in part)} clean")
