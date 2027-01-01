"""Copy the picked photos to photos_real400/, write labels.csv and draw numbered sheets for the review."""
import collections
import csv
import json
import shutil
from pathlib import Path

from PIL import Image

import real400_pick as P
import real400_sheets as Z

OUT, RESULTS = P.REPO / "photos_real400", P.REPO / "results" / "real400"
SHEETS = OUT / "sheets"
FIELDS = ["id", "file", "bin", "item", "v2_knows_item", "debatable", "item_sorted_by_eye", "source", "source_id", "source_label",
          "copy_check_score", "title", "creator", "license", "page", "review"]


def main():
    if (RESULTS / "frozen_sha256.csv").exists():
        raise SystemExit("The set is frozen, so this script is switched off. Nothing was changed.")
    scores = json.load(open(P.CAND / "copy_scores.json"))
    rows, count = P.picks(), collections.Counter()
    missing = [r["file"] for r in rows if r["file"] not in scores]
    assert not missing, f"run the copy check first: {len(missing)} photos have no score"
    for b in ("recycling", "compost", "landfill", "hazardous"):
        shutil.rmtree(OUT / b, ignore_errors=True)          # only this script's own copies
        (OUT / b).mkdir(parents=True)
    shutil.rmtree(SHEETS, ignore_errors=True)
    done = []
    for r in rows:
        count[r["bin"]] += 1
        ident = f"{r['bin'][0].upper()}{count[r['bin']]:03d}"
        dest = OUT / r["bin"] / f"{ident}.jpg"
        shutil.copyfile(r["file"], dest)
        with Image.open(dest) as im:
            im.load()
        done.append({"id": ident, "file": f"{r['bin']}/{ident}.jpg", "bin": r["bin"], "item": r["kind"], "v2_knows_item": r["known"],
                     "debatable": r["debatable"], "item_sorted_by_eye": r["by_eye"], "source": r["source"], "source_id": r["source_id"],
                     "source_label": r["source_label"], "copy_check_score": scores[r["file"]][0], "title": r.get("title", ""),
                     "creator": r.get("creator", ""), "license": r["license"], "page": r["page"], "review": "waiting"})
    with open(RESULTS / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(done)
    for b in ("recycling", "compost", "landfill", "hazardous"):
        part = [d for d in done if d["bin"] == b]
        for i in range(0, len(part), 50):
            Z.sheet([(OUT / d["file"], f"{d['id']} {d['item'].replace('_', ' ')}") for d in part[i:i + 50]],
                    SHEETS / f"{b}_{i // 50 + 1}.png", cols=10, size=190, lines=2)
    print(dict(count), "total", len(done))
    print("known / new:", {b: [sum(d["bin"] == b and d["v2_knows_item"] == k for d in done) for k in (1, 0)] for b in count})
    print("source:", dict(collections.Counter(d["source"] for d in done)), "kinds:", len({d["item"] for d in done}))
    print("debatable:", sum(d["debatable"] for d in done), "sorted by eye:", sum(d["item_sorted_by_eye"] for d in done))
    print({k: n for k, n in collections.Counter(d["item"] for d in done).items()})


if __name__ == "__main__":
    main()
