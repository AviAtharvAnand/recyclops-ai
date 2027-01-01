"""Step 3 of the real-life test: v2 and Claude Haiku choose a bin for each photo.

  .venv/bin/python scripts/real400_test.py check   free checks: frozen set, v2, and what gets sent to Claude
  .venv/bin/python scripts/real400_test.py trial   ask about 8 photos from outside the set (costs money)
  .venv/bin/python scripts/real400_test.py run     ask about all 349 photos (costs money)

Every Claude answer is saved right away, so a stopped run continues where it left off.
"""
import base64
import csv
import hashlib
import io
import json
import os
import random
import statistics
import sys
import time
from datetime import datetime, timezone

import yaml
from PIL import Image, ImageOps

import api_test as old
import real400_freeze as frozen

ROOT, OUT = old.ROOT, frozen.OUT
BINS = ["recycling", "compost", "landfill", "hazardous"]
MODEL, EFFORT, MAX_TOKENS = "claude-haiku-5-5", "medium", 2048     # the same settings as the first test
BUDGET = 1.00       # dollars, trial and full run together
WORST_CALL = old.WORST_CALL
TRIAL, ANSWERS, V2 = OUT / "trial_answers.jsonl", OUT / "claude_answers.jsonl", OUT / "v2_answers.csv"

PROMPT = """\
This photo shows an item someone wants to throw away. Decide which bin the main item belongs in, using these rules:

- recycling: paper and cardboard, and containers made of metal, glass or rigid plastic. Treat a dirty container as if it had been emptied and rinsed.
- compost: food waste, plant and yard waste, and used plain paper products that have no plastic coating.
- landfill: anything that does not belong in the other bins, including soft plastic packaging and film, foam, plastic-coated paper, and small loose plastic items.
- hazardous: electronics, batteries, light bulbs of every type, and household chemicals, including the containers they come in.

Pick exactly one bin, even if you are unsure. Also give your confidence that the bin is right, as a whole number from 0 (a pure guess) to 100 (certain)."""

SCHEMA = {
    "type": "object",
    "properties": {
        "bin": {"type": "string", "enum": BINS},
        "confidence": {"type": "integer", "description": "Whole number from 0 to 100"},
    },
    "required": ["bin", "confidence"],
    "additionalProperties": False,
}
SETTINGS = {"model": MODEL, "effort": EFFORT, "max_tokens": MAX_TOKENS, "longest_side_px": old.MAX_SIDE}
# Saved answers are only reused when this matches, so two different prompts can never get mixed.
FINGERPRINT = hashlib.sha256(json.dumps([SETTINGS, PROMPT, SCHEMA]).encode()).hexdigest()[:12]
PROMPT_TEXT = (f"SETTINGS\n{json.dumps(SETTINGS | {'fingerprint': FINGERPRINT}, indent=2)}\n\n"
               f"PROMPT (sent after the photo)\n{PROMPT}\n\nANSWER FORMAT\n{json.dumps(SCHEMA, indent=2)}\n")


def build_request(jpeg):
    """Everything Claude gets: the picture and the prompt. No names, labels or v2 answers."""
    return {
        "model": MODEL, "max_tokens": MAX_TOKENS, "thinking": {"type": "adaptive"},
        "output_config": {"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
        "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                         "data": base64.standard_b64encode(jpeg).decode()}},
            {"type": "text", "text": PROMPT}]}],
    }


def read_answer(message):
    """Return (status, bin, confidence). Any status except 'ok' counts as wrong."""
    if message.stop_reason != "end_turn":
        return message.stop_reason, None, None
    try:
        data = json.loads("".join(b.text for b in message.content if b.type == "text"))
        bin_, conf = data["bin"], data["confidence"]
    except (ValueError, KeyError, TypeError):
        return "invalid", None, None
    if bin_ not in BINS or type(conf) is not int or not 0 <= conf <= 100:
        return "invalid", None, None
    return "ok", bin_, conf


def saved(path):
    return [json.loads(line) for line in open(path)] if path.exists() else []


def ask_all(photos, dest):
    """photos: list of (name, path). The name is only used in the saved file and is never sent."""
    import anthropic

    prompt_file = OUT / "prompt.txt"
    if not prompt_file.exists() or prompt_file.read_text() != PROMPT_TEXT:
        sys.exit("STOPPED: prompt.txt does not match this prompt. Run 'check' first.")
    spent = sum(a["cost_usd"] + a["retries"] * WORST_CALL for a in saved(TRIAL) + saved(ANSWERS))
    done = {a["file"] for a in saved(dest) if a["fingerprint"] == FINGERPRINT}
    todo = [p for p in photos if p[0] not in done]
    print(f"{len(photos) - len(todo)} already saved, {len(todo)} to ask, ${spent:.4f} spent so far", flush=True)
    client, failures = old.make_client(), 0
    with open(dest, "a") as out:
        for n, (name, path) in enumerate(todo, 1):
            if spent + 4 * WORST_CALL > BUDGET:
                sys.exit(f"STOPPED: the next photo could pass ${BUDGET:.2f} (spent ${spent:.4f})")
            start = time.perf_counter()
            jpeg = old.shrink(path)
            try:
                raw = client.messages.with_raw_response.create(**build_request(jpeg))
                message = raw.parse()
            except (anthropic.APIConnectionError, anthropic.APIStatusError) as e:
                if isinstance(e, anthropic.APIStatusError) and e.status_code in (400, 401, 403, 404):
                    sys.exit(f"STOPPED: Anthropic did not accept the request: {e.message}")
                failures += 1          # not saved, so the same command asks about it again
                spent += 4 * WORST_CALL
                print(f"no answer after 3 retries ({type(e).__name__}); will need another run", flush=True)
                if failures >= 5:
                    sys.exit("STOPPED: too many network errors. Run again later to continue.")
                continue
            seconds = time.perf_counter() - start
            status, bin_, conf = read_answer(message)
            use = message.usage
            tokens_in = (use.input_tokens + (use.cache_creation_input_tokens or 0)
                         + (use.cache_read_input_tokens or 0))
            cost = tokens_in * old.PRICE_IN + use.output_tokens * old.PRICE_OUT
            out.write(json.dumps({
                "file": name, "status": status, "bin": bin_, "confidence": conf,
                "seconds": round(seconds, 3), "retries": raw.retries_taken, "input_tokens": tokens_in,
                "output_tokens": use.output_tokens, "cost_usd": round(cost, 8), "model": message.model,
                "fingerprint": FINGERPRINT,
                "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")
            out.flush()
            os.fsync(out.fileno())
            spent += cost + raw.retries_taken * WORST_CALL
            if n % 50 == 0:
                print(f"{n}/{len(todo)} asked, ${spent:.4f} spent", flush=True)
    return {a["file"]: a for a in saved(dest) if a["fingerprint"] == FINGERPRINT}


def load_v2():
    """Return a function: photo path -> (class, bin, confidence, seconds)."""
    import ncnn
    import numpy as np

    bins = yaml.safe_load((ROOT / "bin_map.yaml").read_text())
    folder = ROOT / "models" / "v2_yolo26n-cls_224_ncnn"
    names = yaml.safe_load((folder / "metadata.yaml").read_text())["names"]
    net = ncnn.Net()
    net.load_param(str(folder / "model.ncnn.param"))
    net.load_model(str(folder / "model.ncnn.bin"))

    def predict(path):
        start = time.perf_counter()
        with Image.open(path) as im:
            # Turn sideways phone photos upright, exactly as for Claude, so both see the same picture.
            im = ImageOps.exif_transpose(im).convert("RGB")
            w, h = im.size
            s = 224 / min(w, h)
            im = im.resize((max(224, int(w * s)), max(224, int(h * s))), Image.Resampling.BILINEAR)
        left, top = round((im.width - 224) / 2), round((im.height - 224) / 2)
        x = np.asarray(im.crop((left, top, left + 224, top + 224)), dtype=np.float32) / 255
        pixels = np.ascontiguousarray(x.transpose(2, 0, 1))    # keep this variable: the memory fix
        ex = net.create_extractor()
        ex.input("in0", ncnn.Mat(pixels).clone())
        _, out = ex.extract("out0")
        p = np.array(out)
        assert not np.isnan(p).any(), "v2 gave a broken answer"
        name = names[int(p.argmax())]
        return name, bins[name], float(p.max()), time.perf_counter() - start
    return predict


def check():
    rows = frozen.verify()
    if ANSWERS.exists() or TRIAL.exists():
        assert (OUT / "prompt.txt").read_text() == PROMPT_TEXT, "the prompt changed after asking Claude"
    (OUT / "prompt.txt").write_text(PROMPT_TEXT)
    biggest = turned = 0
    for r in rows:
        path = frozen.PHOTOS / r["file"]
        with Image.open(path) as im:
            turned += im.getexif().get(274, 1) != 1
        with Image.open(io.BytesIO(old.shrink(path))) as im:
            biggest = max(biggest, *im.size)
            assert not im.getexif() and not {"comment", "icc_profile", "xmp"} & set(im.info), r["file"]
    print(f"shrunk photos: longest side {biggest} px, no metadata left; {turned} sideways photos get turned upright")
    body = json.dumps(build_request(b""))
    print("file names or v2 in the request:", [w for w in (".jpg", "v2", "R0", "C0", "L0", "H0") if w in body] or "none")
    predict = load_v2()
    with open(ROOT / "results" / "v2_predictions.csv", newline="") as f:
        first = list(csv.DictReader(f))
    got = [predict(old.PHOTOS / r["file"]) for r in first]
    print(f"v2 on the first test's photos: same answer as before {sum(g[0] == r['pred'] for g, r in zip(got, first))}/800, "
          f"biggest confidence difference {max(abs(g[2] - float(r['conf'])) for g, r in zip(got, first)):.4f}")


def trial():
    """Two random photos per bin from the first test's 800, which are all outside the frozen set."""
    frozen.verify()
    rows, _ = old.load_rows()
    rng = random.Random(400)
    picked = [r for b in BINS for r in rng.sample([r for r in rows if r["bin"] == b], 2)]
    answers, predict = ask_all([(r["file"], old.PHOTOS / r["file"]) for r in picked], TRIAL), load_v2()
    print(f"\n{'photo':<34}{'true bin':<11}{'Claude':<11}{'sure':>4}{'sec':>7}{'cost $':>10}   v2")
    for r in picked:
        a, v = answers[r["file"]], predict(old.PHOTOS / r["file"])
        print(f"{r['file'].split('/')[1]:<34}{r['bin']:<11}{a['bin'] or a['status']:<11}{a['confidence']!s:>4}"
              f"{a['seconds']:>7.2f}{a['cost_usd']:>10.6f}   {v[1]} ({v[0]}, {v[2]:.1%})")
    got = [answers[r["file"]] for r in picked]
    costs, secs, n = [a["cost_usd"] for a in got], [a["seconds"] for a in got], len(frozen.read(frozen.LABELS))
    print(f"\ntrial cost ${sum(costs):.6f}; time median {statistics.median(secs):.2f} s, slowest {max(secs):.2f} s; "
          f"tokens per photo {statistics.mean(a['input_tokens'] for a in got):.0f} in, "
          f"{statistics.mean(a['output_tokens'] for a in got):.0f} out; retries {sum(a['retries'] for a in got)}")
    print(f"estimate for all {n}: ${n * statistics.mean(costs):.3f} (if all cost as much as the priciest: "
          f"${n * max(costs):.3f}), about {n * statistics.mean(secs) / 60:.0f} minutes")


def run():
    rows = frozen.verify()
    predict = load_v2()
    predict(old.PHOTOS / old.load_rows()[0][0]["file"])        # warm up, not timed
    with open(V2, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "item", "bin", "conf", "seconds"])
        for r in rows:
            name, bin_, conf, sec = predict(frozen.PHOTOS / r["file"])
            w.writerow([r["file"], name, bin_, f"{conf:.6f}", f"{sec:.5f}"])
    order = [(r["file"], frozen.PHOTOS / r["file"]) for r in rows]
    random.Random(400).shuffle(order)
    answers = ask_all(order, ANSWERS)
    print(f"{len(answers)} of {len(rows)} photos answered")


if __name__ == "__main__":
    commands = {"check": check, "trial": trial, "run": run}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
