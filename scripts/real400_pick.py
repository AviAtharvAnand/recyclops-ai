"""The chosen photos, by position in each kind's fixed random order (seed 400).

Each list takes the first photos in that order that follow the photo rules. A photo was skipped only for:
several items, item not visible, studio/product shot, not a photo of the item, a face, the same object again,
full of food, or a source label that does not settle the bin. T = TACO/RealWaste order, W = web order, X = second web round.
"""
import collections
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CAND = REPO / "photos_real400" / "_candidates"
R = lambda a, b: list(range(a, b + 1))

# kind -> (bin, known to v2, debatable, sorted by eye inside a source folder, {source list: positions})
PICKS = {
    "plastic_drink_bottles": ("recycling", 1, 0, 0, {"T": R(0, 7) + R(9, 12)}),
    "jugs_detergent_shampoo": ("recycling", 1, 0, 0, {"T": [1, 2, 3, 4, 6, 7, 9, 11]}),
    "aluminum_drink_cans": ("recycling", 1, 0, 0, {"T": R(0, 9)}),
    "steel_food_cans": ("recycling", 1, 0, 0, {"T": [0, 1, 2, 8]}),
    "newspaper_magazines_mail": ("recycling", 1, 0, 1, {"T": [0, 1, 3, 5, 11, 13]}),
    "cardboard_boxes": ("recycling", 1, 0, 1, {"T": [1, 3, 5, 6, 11, 14]}),
    "glass_bottles": ("recycling", 0, 0, 0, {"T": R(0, 3) + R(5, 20)}),
    "glass_jars": ("recycling", 0, 0, 0, {"W": [20, 25, 54, 60, 99]}),
    "plastic_food_tubs": ("recycling", 0, 1, 0, {"T": R(0, 6) + R(8, 15)}),
    "fruit_veg_peels": ("compost", 1, 0, 1, {"T:realwaste_food": [1, 3, 4, 5, 6, 9, 16, 19], "W": [9, 11, 12, 22, 24, 25]}),
    "eggshells": ("compost", 1, 0, 0, {"W": [11, 12, 19, 22, 31, 35, 36, 37, 45, 47]}),
    "coffee_grounds": ("compost", 1, 0, 0, {"W": [1, 12, 20, 25, 26, 33, 36, 41]}),
    "leftovers": ("compost", 1, 1, 1, {"T:realwaste_food": [10, 11, 12, 21, 48], "W": [1, 10, 12]}),
    "napkins_tissues": ("compost", 1, 1, 0, {"T": R(0, 9)}),
    "tea_bags": ("compost", 0, 1, 0, {"W": [2, 6, 9, 13, 17, 19, 20, 24, 34, 36, 37, 39]}),
    "coffee_filters": ("compost", 0, 0, 0, {"W": [8, 12, 23, 36, 38, 50]}),
    "dead_leaves": ("compost", 0, 0, 1, {"T:realwaste_vegetation": [16, 42, 45, 144, 161, 165], "W": [3, 4, 11, 27]}),
    "grass_clippings": ("compost", 0, 0, 1, {"T:realwaste_vegetation": [4, 11, 32, 90, 109, 143]}),
    "twigs": ("compost", 0, 0, 1, {"T:realwaste_vegetation": [3, 21, 30, 36, 51, 125]}),
    "wilted_flowers": ("compost", 0, 0, 1, {"T:realwaste_vegetation": [2, 6, 13, 19, 29, 41, 43, 62, 76], "W": [12]}),
    "chip_bags": ("landfill", 1, 0, 0, {"T": [0, 1, 2], "W": [2, 3, 4, 7, 10, 11, 13, 15, 16, 19, 20, 23, 25, 27, 28, 29, 30]}),
    "other_snack_bags": ("landfill", 1, 0, 0, {"W": [1, 3, 4, 5, 6, 8, 9, 10, 14, 16, 18, 19]}),
    "foam_cups": ("landfill", 1, 0, 0, {"X:foam_cups2": [2, 6, 14, 15, 18]}),
    "plastic_shopping_bags": ("landfill", 0, 1, 0, {"T": R(0, 9)}),
    "plastic_straws": ("landfill", 0, 0, 0, {"T": R(0, 7)}),
    "plastic_utensils": ("landfill", 0, 0, 0, {"T": R(0, 7)}),
    "foam_food_boxes": ("landfill", 0, 0, 0, {"T": [0, 1, 2, 4, 5, 6, 7, 8]}),
    "candy_other_wrappers": ("landfill", 0, 0, 0, {"T": R(0, 7)}),
    "paper_coffee_cups": ("landfill", 0, 0, 0, {"T": R(0, 7)}),
    "batteries_aa_aaa_c_d": ("hazardous", 1, 0, 0, {"W": [1, 20, 25, 26, 35, 38, 41, 42, 46, 47, 48, 49]}),
    "batteries_button": ("hazardous", 1, 0, 0, {"W": [1, 6, 12, 14, 16, 17]}),
    "batteries_lithium": ("hazardous", 1, 0, 0, {"W": [5, 7, 24, 26, 27, 34, 36, 45]}),
    "bulbs_led": ("hazardous", 1, 0, 0, {"X:bulbs_led2": [1, 4, 7, 9, 13, 18]}),
    "bulbs_cfl_tube": ("hazardous", 1, 0, 0, {"X:bulbs_cfl_tube2": [1, 13, 20, 29, 36], "W": [30]}),
    "bulbs_incandescent": ("hazardous", 1, 0, 0, {"W": [8, 10, 12, 21, 26, 29]}),
    "aerosol_cans": ("hazardous", 0, 1, 0, {"T": [0, 1], "W": [5, 6, 9, 10, 11, 14, 17, 33]}),
    "phones": ("hazardous", 0, 1, 0, {"W": [1, 4, 32, 38, 47, 48, 51, 56, 57, 58]}),
    "chargers_cables": ("hazardous", 0, 1, 0, {"W": [3, 7, 8, 24, 25, 30, 42, 43]}),
    "small_electronics": ("hazardous", 0, 1, 0, {"W": [3, 5, 9, 10, 13, 20], "X:remotes": [1, 3]}),
    "paint_cans": ("hazardous", 0, 1, 0, {"W": [5, 6, 11, 14, 20, 28, 37, 38]}),
    "chemical_bottles": ("hazardous", 0, 0, 0, {"W": [11, 22, 25, 29, 34, 36]}),
}


def load(name):
    p = CAND / f"{name}.jsonl"
    return [json.loads(line) for line in open(p)] if p.exists() else []


def tables():
    """Every candidate, by list (T, W, X), kind and position."""
    out, count = {}, collections.Counter()
    for n in ("taco", "real"):
        part = load(n)
        random.Random(400).shuffle(part)
        for r in part:
            out["T", r["kind"], count[r["kind"]]] = r
            count[r["kind"]] += 1
    for tag, n in (("W", "downloaded"), ("X", "downloaded2"), ("W", "downloaded3")):
        for r in load(n):
            out[tag, r["kind"], r["order"]] = r
    return out


def picks():
    table, rows = tables(), []
    for kind, (bin_, known, debatable, by_eye, lists) in PICKS.items():
        for key, places in lists.items():
            tag, _, other = key.partition(":")
            for n in places:
                r = dict(table[tag, other or kind, n])
                p = Path(r["path"])
                r.update(bin=bin_, kind=kind, known=known, debatable=debatable, file=str(p if p.is_absolute() else CAND / p),
                         by_eye=int(by_eye and r["source"] == "RealWaste"), place=f"{key} {n}")
                rows.append(r)
    ids = [r["source_id"] for r in rows]
    assert len(set(r["file"] for r in rows)) == len(rows), "a photo was picked twice"
    print(len(rows), "picked;", dict(collections.Counter(r["bin"] for r in rows)), "repeated source photos:",
          [i for i, n in collections.Counter(ids).items() if n > 1])
    return rows


if __name__ == "__main__":
    picks()
