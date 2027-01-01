"""Collect candidate photos for the real-life test. Reads the raw folders, never changes them.

  python scripts/real400_collect.py web     openly licensed photos from Wikimedia Commons categories (slow, polite)
  python scripts/real400_collect.py off     chip and snack bag snapshots from Open Food Facts
  python scripts/real400_collect.py download  download a random sample of the web photos
  python scripts/real400_collect.py taco    crop unused TACO photos around TACO's own boxes
  python scripts/real400_collect.py real    list unused RealWaste photos

Everything goes to photos_real400/_candidates/ (ignored by git). Labels come only from the source:
its category name, or the photo's own title and tags. No AI model is used.
"""
import collections
import csv
import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
CAND = ROOT / "photos_real400" / "_candidates"
SMART = Path("/mnt/c/Users/athar/OneDrive/Avi/claude stuff/smartbin-ai")
RAW = SMART / "data" / "raw"
MARGIN = 0.25        # same margin around every source box, as a share of its longest side

WIKI = "Web (Wikimedia Commons)"
AGENT = {"User-Agent": "science-fair-photo-search/1.0 (school project; python-urllib)"}
OPEN = re.compile(r"^(cc0|cc by|public domain|pd|no restrictions)", re.I)
NOT_PHOTO = re.compile(r"drawing|diagram|illustration|\blogo|painting by|postage stamp|\bicon\b|engraving|"
                       r"screenshot|micrograph|x-ray|\bmap\b|poster|advertisement|patent")

# kind: Wikimedia Commons categories. People sorted these photos, so the category is the label.
WEB = {
    "tea_bags": ["Used tea bags", "Tea bags"], "coffee_filters": ["Coffee filters"], "coffee_grounds": ["Coffee grounds"],
    "eggshells": ["Egg shells"], "fruit_veg_peels": ["Banana peel", "Orange peels", "Apple cores"],
    "leftovers": ["Stale bread", "Leftovers"], "wilted_flowers": ["Withered plants", "Dead plants", "Wilted flowers"],
    "dead_leaves": ["Dead leaves", "Dry leaves"], "twigs": ["Twigs"],
    "batteries_aa_aaa_c_d": ["AA batteries", "AAA batteries", "D batteries", "C batteries"],
    "batteries_9v": ["PP3 batteries"], "batteries_button": ["Button cells"],
    "batteries_lithium": ["Laptop batteries", "Mobile phone batteries", "18650 batteries", "Lithium-ion batteries"],
    "bulbs_led": ["LED lamps"], "bulbs_cfl_tube": ["Compact fluorescent lamps", "Fluorescent lamps"],
    "bulbs_incandescent": ["Incandescent light bulbs", "Halogen lamps", "Broken light bulbs"],
    "aerosol_cans": ["Spray cans", "Aerosol cans"], "phones": ["Broken mobile phones", "Mobile phones", "Nokia mobile phones"],
    "chargers_cables": ["Mobile phone chargers", "USB cables", "AC adapters"],
    "small_electronics": ["Computer mice", "Headphones", "Earphones", "Remote controls (electronics)"],
    "paint_cans": ["Paint cans", "Paint buckets"],
    "chemical_bottles": ["Motor oil", "Pesticides", "Cleaning products", "Bleaches"],
    "glass_jars": ["Glass jars", "Mason jars", "Jars"],
    "foam_cups": ["Foam cups", "Polystyrene cups", "Expanded polystyrene cups", "Expanded polystyrene"],
}
TACO = {
    "Clear plastic bottle": "plastic_drink_bottles", "Other plastic bottle": "jugs_detergent_shampoo",
    "Drink can": "aluminum_drink_cans", "Food Can": "steel_food_cans", "Corrugated carton": "cardboard_boxes",
    "Magazine paper": "newspaper_magazines_mail", "Glass bottle": "glass_bottles", "Glass jar": "glass_jars",
    "Spread tub": "plastic_food_tubs", "Disposable food container": "plastic_food_tubs",
    "Tissues": "napkins_tissues", "Food waste": "fruit_veg_peels", "Crisp packet": "chip_bags",
    "Foam cup": "foam_cups", "Single-use carrier bag": "plastic_shopping_bags", "Plastic straw": "plastic_straws",
    "Plastic utensils": "plastic_utensils", "Foam food container": "foam_food_boxes",
    "Other plastic wrapper": "candy_other_wrappers", "Paper cup": "paper_coffee_cups",
    "Aerosol": "aerosol_cans", "Battery": "batteries_aa_aaa_c_d",
}

def used_ids():
    """Every photo ID in v2's data, by source, and every original file behind the earlier 800."""
    used = collections.defaultdict(set)
    with open(SMART / "data/prepared/v2/manifest.csv", encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            source, ident = r["photo_id"].split(":", 1)
            used[source].add(ident)
            used["pages"].add(r["page"])
    with open(ROOT / "photos/credits.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            used["earlier800"].add(r["original"])
            used["pages"].add(r["page"])
    return used


def save(name, rows):
    with open(CAND / f"{name}.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    print(name, len(rows), dict(collections.Counter(r["kind"] for r in rows)))


def crop(src, box, dest, size, limit=900):
    """Crop around a source box. Returns False if the photo does not match the size the source recorded."""
    with Image.open(src) as im:
        if im.size != size:                 # stored sideways: turn it the way it was labelled
            im = ImageOps.exif_transpose(im)
        if abs(im.width / im.height - size[0] / size[1]) > 0.01:
            return False
        box = [v * im.width / size[0] for v in box]
        im = im.convert("RGB")
        x, y, w, h = box
        m = MARGIN * max(w, h)
        im = im.crop((max(0, int(x - m)), max(0, int(y - m)), min(im.width, int(x + w + m)), min(im.height, int(y + h + m))))
        im.thumbnail((limit, limit))
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, "JPEG", quality=92)
    return True


def crowded(box, others):
    """True if another labelled item fills more than 5% of the crop."""
    x, y, w, h = box
    m = MARGIN * max(w, h)
    a, b, c, d = x - m, y - m, x + w + m, y + h + m
    for X, Y, W, H in others:
        overlap = max(0, min(c, X + W) - max(a, X)) * max(0, min(d, Y + H) - max(b, Y))
        if overlap > 0.05 * (c - a) * (d - b):
            return True
    return False


def boxed(name, jobs):
    """Crop many boxes at once. Each job is (source file, box, output row, size)."""
    with ThreadPoolExecutor(12) as pool:
        fits = list(pool.map(lambda j: crop(j[0], j[1], CAND / j[2]["path"], j[3]), jobs))
    print("size did not match:", fits.count(False))
    save(name, [j[2] for j, ok in zip(jobs, fits) if ok])


def taco():
    used = used_ids()["taco"]
    data = json.load(open(RAW / "taco/annotations.json"))
    names = {c["id"]: c["name"] for c in data["categories"]}
    images = {i["id"]: i for i in data["images"]}
    per = collections.defaultdict(list)
    for a in data["annotations"]:
        per[a["image_id"]].append(a)
    jobs, why = [], collections.Counter()
    for ident, anns in per.items():
        if str(ident) in used:
            why["photo used by v2"] += 1
            continue
        info, seen = images[ident], set()
        for a in sorted(anns, key=lambda a: -a["bbox"][2] * a["bbox"][3]):
            kind = TACO.get(names[a["category_id"]])
            if not kind or kind in seen:
                continue
            if max(a["bbox"][2:]) < 150 or min(a["bbox"][2:]) < 25:
                why["item too small"] += 1
            elif crowded(a["bbox"], [b["bbox"] for b in anns if b is not a]):
                why["another item in the crop"] += 1
            else:
                seen.add(kind)
                jobs.append((RAW / "taco" / info["file_name"], a["bbox"], {
                    "kind": kind, "source": "TACO", "source_id": f"taco:{ident}", "source_label": names[a["category_id"]],
                    "path": f"taco/{kind}/{ident}_{a['id']}.jpg", "page": info["flickr_url"], "title": "",
                    "creator": "TACO contributors", "license": "TACO: CC, version not stated", "raw": f"taco/{info['file_name']}"}, (info["width"], info["height"])))
    print("left out:", dict(why))
    boxed("taco", jobs)


def real():
    used, rows = used_ids()["earlier800"], []
    base = RAW / "realwaste/extracted/realwaste-main/RealWaste"
    kinds = {"Paper": "newspaper_magazines_mail", "Cardboard": "cardboard_boxes",
             "Food Organics": "realwaste_food", "Vegetation": "realwaste_vegetation"}
    for label, kind in kinds.items():
        for p in sorted((base / label).glob("*.jpg")):
            raw = p.relative_to(SMART).as_posix()
            if raw not in used:
                rows.append({"kind": kind, "source": "RealWaste", "source_id": f"realwaste:{p.stem}", "source_label": label,
                             "path": str(p), "page": "https://doi.org/10.24432/C5SS4G", "title": p.stem,
                             "creator": "S. Single, S. Iranmanesh, R. Raad (2023)", "license": "CC BY 4.0", "raw": raw})
    save("real", rows)


def fetch(url, tries=(0, 6, 12, 25, 40)):
    for wait in tries:
        time.sleep(wait)
        try:
            body = urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=25).read()
            if body.startswith(b'{"error"'):          # "too busy" arrives looking like a normal reply
                raise OSError(json.loads(body)["error"]["code"])
            return body
        except Exception as e:
            error = e
    print("gave up:", error, url[:120], flush=True)
    return None


def clean(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()


def web(table=None, name="web"):
    """List Wikimedia Commons photos by category, one request at a time. Open licenses and JPEGs only."""
    used, seen = used_ids(), set()
    with open(CAND / f"{name}.jsonl", "w") as f:
        for kind, cats in (table or WEB).items():
            for cat in cats:
                more, found, kept = {}, 0, 0
                for _ in range(3):
                    raw = fetch("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
                        "action": "query", "generator": "categorymembers", "gcmtitle": f"Category:{cat}", "gcmtype": "file",
                        "gcmlimit": 50, "format": "json", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
                        "iiurlwidth": 960, "iiextmetadatafilter": "LicenseShortName|Artist|ImageDescription|Categories", **more}))
                    data = json.loads(raw) if raw else {}
                    for r in data.get("query", {}).get("pages", {}).values():
                        found += 1
                        info = (r.get("imageinfo") or [{}])[0]
                        meta = {k: clean(v["value"]) for k, v in info.get("extmetadata", {}).items()}
                        ident, page = f"commons:{r['pageid']}", info.get("descriptionurl", "")
                        title = r["title"][5:].rsplit(".", 1)[0]
                        text = f"{title} {meta.get('ImageDescription', '')} {meta.get('Categories', '')}".lower()
                        if (ident in seen or str(r["pageid"]) in used["commons"] or page in used["pages"]
                                or NOT_PHOTO.search(text) or info.get("mime") != "image/jpeg"
                                or min(info.get("width", 0), info.get("height", 0)) < 400
                                or not OPEN.search(meta.get("LicenseShortName", ""))):
                            continue
                        seen.add(ident)
                        kept += 1
                        f.write(json.dumps({"kind": kind, "source": WIKI, "source_id": ident, "source_label": f"Category: {cat}",
                                            "title": title, "tags": text[:400], "page": page, "thumb": info["thumburl"],
                                            "creator": meta.get("Artist", "")[:120], "license": meta["LicenseShortName"]}) + "\n")
                    f.flush()
                    time.sleep(2)
                    more = data.get("continue", {})
                    if not more:
                        break
                print(kind, "|", cat, "|", found, "found", kept, "kept", flush=True)


# Second round: correct album names for kinds where the first names were missing or too broad.
WEB2 = {
    "foam_cups2": ["Styrofoam cups", "Styrofoam cups of sweet tea", "Expanded polystyrene cups"],
    "batteries_9v2": ["9V batteries", "PP3 batteries"],
    "bulbs_led2": ["LED light bulbs", "LED light bulbs with Edison screw", "LED filament lamps"],
    "bulbs_cfl_tube2": ["Compact fluorescent light bulbs", "Compact fluorescent light bulbs with Edison screw",
                        "Compact fluorescent lamps with B22 base"],
    "remotes": ["Television remote controls", "Remote controls", "Universal remote controls"],
}


def web2():
    """List and download the second round, one photo at a time so Wikimedia is not overloaded."""
    web(WEB2, "web2")
    rows = [json.loads(line) for line in open(CAND / "web2.jsonl")]
    random.Random(400).shuffle(rows)
    count, good = collections.Counter(), []
    for r in rows:
        count[r["kind"]] += 1
        r["order"], r["path"] = count[r["kind"]], f"web/{r['kind']}/{r['source_id'].replace(':', '_')}.jpg"
        if r["order"] > 45:
            continue
        dest = CAND / r["path"]
        if not dest.exists():
            body = fetch(r["thumb"], (0, 15))
            time.sleep(1)
            if body is None:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        good.append(r)
        save("downloaded2", good)
    print("downloaded2", len(good), dict(collections.Counter(r["kind"] for r in good)))


def jars():
    """More glass jars: the next 60 in the same fixed random order as download()."""
    rows = [json.loads(line) for n in ("web", "off") for line in open(CAND / f"{n}.jsonl")]
    random.Random(400).shuffle(rows)
    rows = [r for r in rows if r["kind"] == "glass_jars"]
    good = []
    for n, r in enumerate(rows[:120], 1):
        if n <= 60:
            continue
        r["order"], r["path"] = n, f"web/glass_jars/{r['source_id'].replace(':', '_')}.jpg"
        dest = CAND / r["path"]
        if not dest.exists():
            body = fetch(r["thumb"], (0, 15))
            time.sleep(1)
            if body is None:
                continue
            dest.write_bytes(body)
        good.append(r)
        save("downloaded3", good)
    print("downloaded3", len(good))


def off():
    """Front-of-pack snapshots from Open Food Facts. The product's own category is the label."""
    used, rows = used_ids(), []
    old = {i for i in used["off"]} | {m.group(1) for p in used["pages"] if (m := re.search(r"/product/(\d+)", p or ""))}
    for kind, cat in [("chip_bags", "potato-crisps"), ("chip_bags", "corn-chips"), ("other_snack_bags", "popcorn"),
                      ("other_snack_bags", "pretzels"), ("other_snack_bags", "puffed-salty-snacks-made-from-maize")]:
        for page in (3, 6):
            raw = fetch("https://world.openfoodfacts.org/api/v2/search?" + urllib.parse.urlencode({
                "categories_tags": f"en:{cat}", "fields": "code,product_name,image_front_url,creator", "page_size": 60, "page": page}))
            got = json.loads(raw).get("products", []) if raw else []
            new = [p for p in got if p.get("image_front_url") and p["code"] not in old]
            old |= {p["code"] for p in new}
            rows += [{"kind": kind, "source": "Web (Open Food Facts)", "source_id": f"off:{p['code']}", "source_label": f"Category: {cat}",
                      "title": p.get("product_name", ""), "page": f"https://world.openfoodfacts.org/product/{p['code']}",
                      "thumb": p["image_front_url"].replace(".400.jpg", ".full.jpg"), "creator": p.get("creator", ""),
                      "license": "CC BY-SA 3.0"} for p in new]
            print(kind, cat, page, len(got), len(new), flush=True)
            time.sleep(6)
    save("off", rows)


def download(per_kind=60):
    """Download the first photos of each kind, in a fixed random order (seed 400)."""
    rows = [json.loads(line) for n in ("web", "off") if (CAND / f"{n}.jsonl").exists() for line in open(CAND / f"{n}.jsonl")]
    random.Random(400).shuffle(rows)
    count, todo = collections.Counter(), []
    for r in rows:
        count[r["kind"]] += 1
        r["path"] = f"web/{r['kind']}/{r['source_id'].replace(':', '_')}.jpg"
        r["order"] = count[r["kind"]]
        if count[r["kind"]] <= per_kind:
            todo.append(r)

    def one(r):
        dest = CAND / r["path"]
        if not dest.exists():
            body = fetch(r["thumb"], (0, 8, 20))
            time.sleep(0.4)
            if body is None:
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        try:
            with Image.open(dest) as im:
                im.verify()
            return True
        except Exception:
            dest.unlink()
            return False

    with ThreadPoolExecutor(3) as pool:
        good = list(pool.map(one, todo))
    save("downloaded", [r for r, ok in zip(todo, good) if ok])


if __name__ == "__main__":
    {"web": web, "web2": web2, "jars": jars, "taco": taco, "off": off, "download": download, "real": real}[sys.argv[1]]()
