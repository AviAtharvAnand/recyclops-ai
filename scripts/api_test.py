"""Compare my v2 model with Claude Haiku on the same 800 trash photos.

Run from the repo folder:
  .venv/bin/python scripts/api_test.py check     check the data (free)
  .venv/bin/python scripts/api_test.py time-v2   time my v2 model on this PC (free)
  .venv/bin/python scripts/api_test.py trial     ask Claude about 10 photos (costs money)
  .venv/bin/python scripts/api_test.py run       ask Claude about all 800 (costs money)
  .venv/bin/python scripts/api_test.py score     score A, B and C and draw the charts (free)

Every answer is saved right away, so a stopped run continues where it left off.
"""
import base64
import csv
import hashlib
import io
import json
import math
import os
import random
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "photos"
OUT = ROOT / "results" / "api_vs_v2"
ANSWERS = OUT / "claude_answers.jsonl"
V2_TIMES = OUT / "v2_times.csv"

# ---------- Settings for Claude ----------
MODEL = "claude-haiku-5-5"
EFFORT = "medium"          # Haiku 5.5's normal setting
MAX_TOKENS = 2048          # room for Claude's thinking plus the short answer
MAX_SIDE = 640
PRICE_IN = 0.10 / 1e6      # dollars per token, from Anthropic's pricing page, 2026-12-30
PRICE_OUT = 0.50 / 1e6
BUDGET = 1.00              # stop before the total could pass this many dollars
WORST_CALL = 4000 * PRICE_IN + MAX_TOKENS * PRICE_OUT  # most one request should cost

CLASSES = {
    "plastic_bottle": "a plastic bottle or jug, such as for water, soda or soap",
    "aluminum_can": "a metal drink or food can",
    "paper": "paper, such as sheets, newspaper, magazines, envelopes or paper bags",
    "cardboard": "cardboard, such as shipping boxes, cereal boxes or cartons",
    "food_scraps": "leftover or spoiled food, peels, cores, bones or other food waste",
    "tissue": "a used or crumpled tissue, napkin or paper towel",
    "chip_bag": "a chip bag, candy wrapper or similar crinkly snack packaging",
    "foam_cup": "a foam (Styrofoam) cup or foam food container",
    "battery": "a battery of any size or type",
    "light_bulb": "a light bulb or light tube of any type",
    "empty": "no trash item is visible, only an empty surface or background",
}

PROMPT = (
    "This photo shows an item someone wants to throw away. "
    "Decide which one of these classes fits the main item best:\n\n"
    + "\n".join(f"- {name}: {text}" for name, text in CLASSES.items())
    + "\n\nPick exactly one class, even if you are unsure. Also give your confidence "
    "that the class is right, as a whole number from 0 (a pure guess) to 100 (certain)."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "item": {"type": "string", "enum": list(CLASSES)},
        "confidence": {"type": "integer", "description": "Whole number from 0 to 100"},
    },
    "required": ["item", "confidence"],
    "additionalProperties": False,
}

# A fingerprint of everything that could change Claude's answers. Saved answers are
# only reused when this matches, so two different prompts can never get mixed.
FINGERPRINT = hashlib.sha256(
    json.dumps([MODEL, EFFORT, MAX_TOKENS, MAX_SIDE, PROMPT, SCHEMA]).encode()
).hexdigest()[:12]


def load_rows():
    """Read v2's saved answers and check that they match the photos and the bin rules."""
    bins = yaml.safe_load((ROOT / "bin_map.yaml").read_text())
    with open(ROOT / "results" / "v2_predictions.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    names = [r["file"] for r in rows]
    on_disk = {p.relative_to(PHOTOS).as_posix() for p in PHOTOS.rglob("*.jpg")}
    assert len(rows) == 800, f"expected 800 rows, found {len(rows)}"
    assert len(set(names)) == 800, "a photo is listed twice"
    assert set(names) == on_disk, "the CSV and the photos folder do not match"
    assert set(bins) == set(CLASSES), "class names differ from bin_map.yaml"
    for r in rows:
        assert bins[r["item"]] == r["bin"] and bins[r["pred"]] == r["pred_bin"], r["file"]
    return rows, bins


def shrink(path):
    """Return a small JPEG made only from the pixels, so no metadata is left in it."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
        clean = Image.new("RGB", im.size)
        clean.paste(im)
    buf = io.BytesIO()
    clean.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def build_request(jpeg):
    """Everything Claude gets: the picture and the prompt. No names, labels or v2 answers."""
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "thinking": {"type": "adaptive"},
        "output_config": {
            "effort": EFFORT,
            "format": {"type": "json_schema", "schema": SCHEMA},
        },
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image", "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": base64.standard_b64encode(jpeg).decode(),
                }},
                {"type": "text", "text": PROMPT},
            ],
        }],
    }


def read_answer(message):
    """Return (status, item, confidence). Any status except 'ok' counts as wrong."""
    if message.stop_reason != "end_turn":
        return message.stop_reason, None, None      # for example 'refusal'
    text = "".join(b.text for b in message.content if b.type == "text")
    try:
        data = json.loads(text)
        item, conf = data["item"], data["confidence"]
    except (ValueError, KeyError, TypeError):
        return "invalid", None, None
    if item not in CLASSES or type(conf) is not int or not 0 <= conf <= 100:
        return "invalid", None, None
    return "ok", item, conf


def load_saved():
    if not ANSWERS.exists():
        return []
    return [json.loads(line) for line in ANSWERS.read_text().splitlines() if line.strip()]


def make_client():
    from anthropic import Anthropic
    from dotenv import dotenv_values

    key = dotenv_values(ROOT / ".env").get("SMARTBIN_API_KEY")
    if not key:
        sys.exit("SMARTBIN_API_KEY was not found in .env")
    # Forget any other Anthropic settings on this computer, so only my key is used.
    for name in [n for n in os.environ if n.startswith("ANTHROPIC_")]:
        del os.environ[name]
    return Anthropic(api_key=key, max_retries=3, timeout=60)


def save_prompt():
    settings = {"model": MODEL, "effort": EFFORT, "max_tokens": MAX_TOKENS,
                "longest_side_px": MAX_SIDE, "fingerprint": FINGERPRINT}
    (OUT / "prompt.txt").write_text(
        f"SETTINGS\n{json.dumps(settings, indent=2)}\n\n"
        f"PROMPT (sent after the photo)\n{PROMPT}\n\n"
        f"ANSWER FORMAT\n{json.dumps(SCHEMA, indent=2)}\n")


def ask_all(rows):
    """Ask Claude about each photo that has no saved answer yet."""
    import anthropic

    OUT.mkdir(parents=True, exist_ok=True)
    save_prompt()
    saved = load_saved()
    # Old prompts and hidden retries still count toward the budget.
    spent = sum(a["cost_usd"] + a["retries"] * WORST_CALL for a in saved)
    done = {a["file"] for a in saved if a["fingerprint"] == FINGERPRINT}
    todo = [r for r in rows if r["file"] not in done]
    print(f"{len(rows) - len(todo)} already saved, {len(todo)} to ask, ${spent:.4f} spent so far")

    client = make_client()
    failures = 0
    with open(ANSWERS, "a") as out:
        for n, row in enumerate(todo, 1):
            if spent + 4 * WORST_CALL > BUDGET:
                sys.exit(f"STOPPED: the next photo could pass ${BUDGET:.2f} (spent ${spent:.4f})")
            start = time.perf_counter()
            jpeg = shrink(PHOTOS / row["file"])
            try:
                raw = client.messages.with_raw_response.create(**build_request(jpeg))
                message = raw.parse()
            except (anthropic.AuthenticationError, anthropic.PermissionDeniedError,
                    anthropic.NotFoundError, anthropic.BadRequestError) as e:
                sys.exit(f"STOPPED: Anthropic did not accept the request: {e.message}")
            except (anthropic.APIConnectionError, anthropic.APIStatusError) as e:
                # Not saved, so running the same command again will ask about it again.
                failures += 1
                spent += 4 * WORST_CALL
                print(f"no answer after 3 retries ({type(e).__name__}); will need another run")
                if failures >= 5:
                    sys.exit("STOPPED: too many network errors. Run again later to continue.")
                continue
            seconds = time.perf_counter() - start
            status, item, conf = read_answer(message)
            use = message.usage
            tokens_in = (use.input_tokens + (use.cache_creation_input_tokens or 0)
                         + (use.cache_read_input_tokens or 0))
            cost = tokens_in * PRICE_IN + use.output_tokens * PRICE_OUT
            answer = {
                "file": row["file"], "status": status, "item": item, "confidence": conf,
                "seconds": round(seconds, 3), "retries": raw.retries_taken,
                "input_tokens": tokens_in, "output_tokens": use.output_tokens,
                "cost_usd": round(cost, 8), "model": message.model,
                "fingerprint": FINGERPRINT,
                "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            out.write(json.dumps(answer) + "\n")
            out.flush()
            os.fsync(out.fileno())
            spent += cost + raw.retries_taken * WORST_CALL
            if n % 50 == 0:
                print(f"{n}/{len(todo)} asked, ${spent:.4f} spent", flush=True)
    return {a["file"]: a for a in load_saved() if a["fingerprint"] == FINGERPRINT}


def trial_rows(rows):
    """One random photo of each of the 10 items in the test, which covers all 4 bins."""
    rng = random.Random(2026)
    return [rng.choice([r for r in rows if r["item"] == item])
            for item in CLASSES if any(r["item"] == item for r in rows)]


def trial():
    rows, bins = load_rows()
    picked = trial_rows(rows)
    answers = ask_all(picked)
    got = [(r, answers[r["file"]]) for r in picked if r["file"] in answers]
    print(f"\n{'true item':<15}{'Claude':<15}{'sure':>5}{'bin ok':>8}{'v2':>16}{'sec':>7}{'cost $':>10}")
    for r, a in got:
        ok = "yes" if a["item"] and bins[a["item"]] == r["bin"] else "NO"
        print(f"{r['item']:<15}{a['item'] or a['status']:<15}{str(a['confidence']):>5}{ok:>8}"
              f"{r['pred']:>16}{a['seconds']:>7.2f}{a['cost_usd']:>10.6f}")
    if not got:
        return
    secs = [a["seconds"] for _, a in got]
    costs = [a["cost_usd"] for _, a in got]
    mean = statistics.mean(costs)
    print(f"\ntime per photo: median {statistics.median(secs):.2f} s, slowest {max(secs):.2f} s")
    print(f"tokens per photo: {statistics.mean(a['input_tokens'] for _, a in got):.0f} in, "
          f"{statistics.mean(a['output_tokens'] for _, a in got):.0f} out; "
          f"retries: {sum(a['retries'] for _, a in got)}")
    print(f"trial cost: ${sum(costs):.6f}")
    print(f"estimate for all 800: ${800 * mean:.3f} (if every photo cost as much as the "
          f"priciest: ${800 * max(costs):.3f}), about {800 * statistics.mean(secs) / 60:.0f} minutes")


def time_v2():
    """Time v2 on each photo, and check that it still gives the answers saved in the CSV."""
    import ncnn
    import numpy as np

    rows, _ = load_rows()
    folder = ROOT / "models" / "v2_yolo26n-cls_224_ncnn"
    names = yaml.safe_load((folder / "metadata.yaml").read_text())["names"]
    net = ncnn.Net()
    net.load_param(str(folder / "model.ncnn.param"))
    net.load_model(str(folder / "model.ncnn.bin"))

    def predict(path):
        with Image.open(path) as im:
            im = im.convert("RGB")
            w, h = im.size
            s = 224 / min(w, h)
            im = im.resize((max(224, int(w * s)), max(224, int(h * s))), Image.Resampling.BILINEAR)
        left, top = round((im.width - 224) / 2), round((im.height - 224) / 2)
        x = np.asarray(im.crop((left, top, left + 224, top + 224)), dtype=np.float32) / 255
        # Keep the pixels in a variable: ncnn borrows this memory, so if Python frees it
        # before clone() copies it, the model sees garbage and gives random answers.
        pixels = np.ascontiguousarray(x.transpose(2, 0, 1))
        ex = net.create_extractor()
        ex.input("in0", ncnn.Mat(pixels).clone())
        _, out = ex.extract("out0")
        return np.array(out)

    for r in rows[:5]:                 # warm up, not timed
        predict(PHOTOS / r["file"])
    times, same, gaps = [], 0, []
    for r in rows:
        start = time.perf_counter()
        p = predict(PHOTOS / r["file"])
        times.append(time.perf_counter() - start)
        same += names[int(p.argmax())] == r["pred"]
        assert not np.isnan(p).any(), "v2 gave a broken answer"
        gaps.append(abs(float(p.max()) - float(r["conf"])))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(V2_TIMES, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "seconds"])
        w.writerows((r["file"], f"{t:.5f}") for r, t in zip(rows, times))
    print(f"v2 time per photo on this PC: median {statistics.median(times) * 1000:.1f} ms, "
          f"slowest {max(times) * 1000:.1f} ms")
    print(f"same answer as the saved CSV: {same}/800; "
          f"biggest confidence difference {max(gaps):.4f}")


def check():
    rows, _ = load_rows()
    print("800 rows match 800 photos, and all bins agree with bin_map.yaml")
    biggest = 0
    for r in rows:
        with Image.open(io.BytesIO(shrink(PHOTOS / r["file"]))) as im:
            biggest = max(biggest, *im.size)
            assert not im.getexif() and not {"comment", "icc_profile", "xmp"} & set(im.info), r["file"]
    print(f"all shrunk photos: longest side {biggest} px, no metadata left")
    body = json.dumps(build_request(b""))
    leaks = [w for w in ("v2", ".jpg", "recycling", "compost", "landfill", "hazardous") if w in body]
    print("words in the request that could give away the answer:", leaks or "none")


# ---------- Scoring (written before the full results were seen) ----------
CUTOFF = 0.80              # the main rule, fixed before the test
OTHER_CUTOFFS = [0.50, 0.60, 0.70, 0.75, 0.85, 0.90, 0.95, 0.99]   # exploratory only
METHODS = {"A": "A: v2", "A80": "A + landfill rule", "B": "B: Claude", "C": "C: hybrid"}


def wilson(k, n):
    """95% range for a percentage (Wilson method). Returns two fractions."""
    z = 1.959964
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return mid - half, mid + half


def mcnemar(first, second):
    """Exact McNemar test. Uses only the photos where exactly one method was right."""
    only1 = sum(a and not b for a, b in zip(first, second))
    only2 = sum(b and not a for a, b in zip(first, second))
    n = only1 + only2
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(only1, only2) + 1)) / 2 ** n)
    return only1, only2, p


def gain_range(first, second):
    """95% range for (second - first), by re-drawing the 800 photos 10,000 times."""
    import numpy as np
    d = np.array(second, dtype=float) - np.array(first, dtype=float)
    rng = np.random.default_rng(2026)
    means = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(10000)]
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def score():
    rows, bins = load_rows()
    answers = {a["file"]: a for a in load_saved() if a["fingerprint"] == FINGERPRINT}
    missing = [r["file"] for r in rows if r["file"] not in answers]
    if missing:
        sys.exit(f"{len(missing)} photos have no Claude answer yet. Use 'run' to finish first.")
    with open(V2_TIMES, newline="") as f:
        v2_seconds = {r["file"]: float(r["seconds"]) for r in csv.DictReader(f)}

    table = []
    for r in rows:
        a = answers[r["file"]]
        conf, sent = float(r["conf"]), float(r["conf"]) < CUTOFF
        t = {"file": r["file"], "true_bin": r["bin"], "true_item": r["item"],
             "A_item": r["pred"], "A_bin": r["pred_bin"], "A_conf": conf,
             "A80_item": "" if sent else r["pred"], "A80_bin": "landfill" if sent else r["pred_bin"],
             "B_item": a["item"] or "", "B_bin": bins[a["item"]] if a["item"] else "",
             "B_conf": a["confidence"], "B_status": a["status"], "C_used": "Claude" if sent else "v2"}
        t["C_item"], t["C_bin"] = (t["B_item"], t["B_bin"]) if sent else (t["A_item"], t["A_bin"])
        for m in METHODS:
            t[f"{m}_bin_ok"] = t[f"{m}_bin"] == r["bin"]
            t[f"{m}_item_ok"] = t[f"{m}_item"] == r["item"]
        t["A_seconds"] = v2_seconds[r["file"]]
        t["B_seconds"] = a["seconds"]
        t["C_seconds"] = round(t["A_seconds"] + (a["seconds"] if sent else 0), 5)
        t["B_cost_usd"] = a["cost_usd"]
        t["C_cost_usd"] = a["cost_usd"] if sent else 0
        table.append(t)
    with open(OUT / "predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(table[0]))
        w.writeheader()
        w.writerows(table)

    out = []       # rows of summary.csv

    def add(section, measure, method, value, count="", total="", low="", high=""):
        out.append([section, measure, method, value, count, total, low, high])

    def share(section, measure, method, oks):
        k, n = sum(oks), len(oks)
        lo, hi = wilson(k, n)
        add(section, measure, method, f"{100 * k / n:.1f}%", k, n, f"{100 * lo:.1f}%", f"{100 * hi:.1f}%")

    items = [i for i in CLASSES if any(t["true_item"] == i for t in table)]
    danger = [t for t in table if t["true_bin"] == "hazardous"]
    normal = [t for t in table if t["true_bin"] != "hazardous"]
    for m, name in METHODS.items():
        share("overall", "right bin", name, [t[f"{m}_bin_ok"] for t in table])
        if m != "A80":     # the landfill rule picks a bin, not an item
            share("overall", "right item", name, [t[f"{m}_item_ok"] for t in table])
        for i in items:
            group = [t for t in table if t["true_item"] == i]
            share("by item", f"{i}: right bin", name, [t[f"{m}_bin_ok"] for t in group])
            if m != "A80":
                share("by item", f"{i}: right item", name, [t[f"{m}_item_ok"] for t in group])
        share("safety", "batteries and bulbs in a wrong bin", name, [not t[f"{m}_bin_ok"] for t in danger])
        share("safety", "batteries and bulbs in landfill", name, [t[f"{m}_bin"] == "landfill" for t in danger])
        share("safety", "normal items in hazardous", name, [t[f"{m}_bin"] == "hazardous" for t in normal])
    for m in "ABC":
        secs = [t[f"{m}_seconds"] for t in table]
        add("speed", "median seconds per photo", METHODS[m], f"{statistics.median(secs):.4f}")
        add("speed", "slowest photo, seconds", METHODS[m], f"{max(secs):.4f}")
        add("cost", "total API cost, dollars", METHODS[m],
            f"{sum(t[f'{m}_cost_usd'] for t in table) if m != 'A' else 0:.4f}")
    for status in sorted({t["B_status"] for t in table}):
        add("Claude answers", f"status: {status}", METHODS["B"], sum(t["B_status"] == status for t in table))
    add("Claude answers", "retries", METHODS["B"], sum(answers[t["file"]]["retries"] for t in table))

    sent = [t for t in table if t["C_used"] == "Claude"]
    for kind in ("bin", "item"):
        a = [t[f"A_{kind}_ok"] for t in sent]
        c = [t[f"C_{kind}_ok"] for t in sent]
        add("hybrid", f"{kind}: fixed by Claude", METHODS["C"], sum(y and not x for x, y in zip(a, c)), "", len(sent))
        add("hybrid", f"{kind}: made worse by Claude", METHODS["C"], sum(x and not y for x, y in zip(a, c)), "", len(sent))
        add("hybrid", f"{kind}: right both ways", METHODS["C"], sum(x and y for x, y in zip(a, c)), "", len(sent))
        add("hybrid", f"{kind}: wrong both ways", METHODS["C"], sum(not x and not y for x, y in zip(a, c)), "", len(sent))
    add("hybrid", "photos sent to Claude", METHODS["C"], len(sent), len(sent), len(table))

    pairs = [("A", "B", "main test"), ("A", "C", "main test"),
             ("B", "C", "extra test"), ("A", "A80", "extra test")]
    for kind in ("bin", "item"):
        for x, y, label in pairs:
            if kind == "item" and y == "A80":
                continue
            first = [t[f"{x}_{kind}_ok"] for t in table]
            second = [t[f"{y}_{kind}_ok"] for t in table]
            only1, only2, p = mcnemar(first, second)
            lo, hi = gain_range(first, second)
            who = f"{METHODS[x]} vs {METHODS[y]}"
            gain = 100 * (sum(second) - sum(first)) / len(table)
            add(label, f"right {kind}: change in points", who, f"{gain:+.1f}", "", len(table),
                f"{100 * lo:+.1f}", f"{100 * hi:+.1f}")
            add(label, f"right {kind}: McNemar p", who, f"{p:.2g}")
            add(label, f"right {kind}: only first right / only second right", who, f"{only1} / {only2}")
    for cut in OTHER_CUTOFFS:
        use = [t["A_conf"] < cut for t in table]
        ok = [t["B_bin_ok"] if s else t["A_bin_ok"] for t, s in zip(table, use)]
        share("EXPLORATORY cutoffs", f"right bin, cutoff {cut:.0%} ({sum(use)} photos sent)", "hybrid", ok)

    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "measure", "method", "value", "count", "out_of", "low_95", "high_95"])
        w.writerows(out)
    for line in out:
        print(" | ".join(str(x) for x in line).rstrip(" |"))
    draw_charts(table, items)


def draw_charts(table, items):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, soft, grid, paper = "#191919", "#666666", "#e4e4e4", "#ffffff"
    colors = {"A": "#257de0", "B": "#f47230", "C": "#00b894", "A80": "#898781"}
    shapes = {"A": "o", "B": "s", "C": "D"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": ink, "axes.labelcolor": soft,
                         "xtick.color": soft, "ytick.color": ink, "figure.facecolor": paper,
                         "axes.facecolor": paper, "axes.edgecolor": grid})

    def tidy(ax):
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=grid, linewidth=0.8)
        ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")

    # Chart 1: overall result with 95% ranges
    order = ["A80", "A", "C", "B"]
    names = {"A80": "A with my landfill rule\n(under 80% sure = landfill)", "A": "A: my v2 model",
             "C": "C: hybrid", "B": "B: Claude Haiku"}
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for y, m in enumerate(order):
        k = sum(t[f"{m}_bin_ok"] for t in table)
        pct = 100 * k / len(table)
        lo, hi = (100 * v for v in wilson(k, len(table)))
        ax.barh(y, pct, height=0.5, color=colors[m])
        ax.plot([lo, hi], [y, y], color=ink, linewidth=1.8)
        ax.text(hi + 1, y, f"{pct:.1f}%", va="center", fontsize=11)
    ax.set_yticks(range(len(order)), [names[m] for m in order], fontsize=11)
    ax.set_xlim(0, 110)
    ax.set_xticks(range(0, 101, 20))
    tidy(ax)
    ax.set_title("How often did each method pick the right bin?", loc="left", fontsize=14, weight="bold", pad=14)
    fig.text(0.01, 0.01, "Black lines are 95% ranges. 800 web photos, not photos from my bin.", fontsize=9, color=soft)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "chart1_right_bin.png", dpi=170)
    plt.close(fig)

    # Chart 2: right bin for each item
    def pct(m, item):
        group = [t[f"{m}_bin_ok"] for t in table if t["true_item"] == item]
        return 100 * sum(group) / len(group)
    order = sorted(items, key=lambda i: pct("A", i))[::-1]
    fig, ax = plt.subplots(figsize=(9, 6.6))
    for y, item in enumerate(order):
        values = [pct(m, item) for m in "ABC"]
        ax.plot([min(values), max(values)], [y, y], color="#c3c2b7", linewidth=2, zorder=1)
    for m, offset in zip("ABC", (0.2, 0, -0.2)):
        ax.scatter([pct(m, i) for i in order], [y + offset for y in range(len(order))], s=75,
                   color=colors[m], marker=shapes[m], edgecolor=paper, linewidth=1.2, zorder=3,
                   label={"A": "A: my v2 model", "B": "B: Claude Haiku", "C": "C: hybrid"}[m])
    counts = {i: sum(t["true_item"] == i for t in table) for i in items}
    ax.set_yticks(range(len(order)), [f"{i.replace('_', ' ')} ({counts[i]})" for i in order], fontsize=11)
    low = min(pct(m, i) for m in "ABC" for i in items)
    ax.set_xlim(max(0, 10 * (low // 10) - 5), 102)
    tidy(ax)
    ax.set_title("Right bin for each kind of item", loc="left", fontsize=14, weight="bold", pad=34)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=3, frameon=False, fontsize=10)
    fig.text(0.01, 0.01, "Number of photos in brackets. Items with few photos are less certain. "
             "The scale does not start at 0%." if ax.get_xlim()[0] > 0 else
             "Number of photos in brackets. Items with few photos are less certain.", fontsize=9, color=soft)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "chart2_by_item.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    commands = {"check": check, "time-v2": time_v2, "trial": trial,
                "run": lambda: ask_all(load_rows()[0]), "score": score}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
