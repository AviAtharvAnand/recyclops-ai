"""Step 4 of the real-life test: score every method from the saved answers. Free, no API calls.
Written while the full run was going, before any of its answers were seen.

  .venv/bin/python scripts/real400_score.py
"""
import collections
import csv
import statistics

import api_test as old
import real400_freeze as frozen
import real400_test as test

OUT, BINS = frozen.OUT, test.BINS
NAMES = {"A": "A: v2", "B": "B: Claude", "C99": "C: hybrid 99%", "C80": "C: hybrid 80%"}
CUTS = {"C99": 0.99, "C80": 0.80}


def build():
    labels = frozen.verify()
    claude = {a["file"]: a for a in test.saved(test.ANSWERS) if a["fingerprint"] == test.FINGERPRINT}
    v2 = {r["file"]: r for r in frozen.read(test.V2)}
    assert set(claude) == set(v2) == {r["file"] for r in labels}, "some photos have no answer yet"
    table = []
    for r in labels:
        a, v = claude[r["file"]], v2[r["file"]]
        conf, sec = float(v["conf"]), float(v["seconds"])
        t = {"id": r["id"], "true_bin": r["bin"], "item": r["item"], "v2_knows_item": r["v2_knows_item"],
             "debatable": r["debatable"], "clean_photo": r["clean_photo"], "source": r["source"],
             "v2_item": v["item"], "v2_conf": conf, "claude_status": a["status"], "claude_conf": a["confidence"],
             "A_bin": v["bin"], "B_bin": a["bin"] or "no answer", "A_sent": 0, "B_sent": 1,
             "A_seconds": sec, "B_seconds": a["seconds"], "A_cost": 0, "B_cost": a["cost_usd"]}
        for m, cut in CUTS.items():
            sent = conf < cut
            t[f"{m}_sent"] = int(sent)
            t[f"{m}_bin"] = t["B_bin"] if sent else t["A_bin"]
            t[f"{m}_seconds"] = round(sec + (a["seconds"] if sent else 0), 5)
            t[f"{m}_cost"] = a["cost_usd"] if sent else 0
        for m in NAMES:
            t[f"{m}_ok"] = int(t[f"{m}_bin"] == t["true_bin"])
        table.append(t)
    return table, sum(a["retries"] for a in claude.values())


def pct(k, n):
    return f"{100 * k / n:.1f}%" if n else "-"


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def main_table(t):
    rows, n = [], len(t)
    ok = {m: sum(x[f"{m}_ok"] for x in t) for m in NAMES}
    rows.append(["**Right bin**"] + [f"**{pct(ok[m], n)}** ({ok[m]}/{n})" for m in NAMES])
    rows.append(["95% range"] + ["{:.1f} to {:.1f}%".format(*(100 * v for v in old.wilson(ok[m], n))) for m in NAMES])
    per = {m: [] for m in NAMES}
    for b in BINS:
        g = [x for x in t if x["true_bin"] == b]
        if g:
            for m in NAMES:
                per[m].append(sum(x[f"{m}_ok"] for x in g) / len(g))
            rows.append([f"{b.capitalize()} ({len(g)})"] + [pct(sum(x[f"{m}_ok"] for x in g), len(g)) for m in NAMES])
    rows.append([f"Average of the {len(per['A'])} bin scores"] + [f"{100 * statistics.mean(per[m]):.1f}%" for m in NAMES])
    hz, normal = [x for x in t if x["true_bin"] == "hazardous"], [x for x in t if x["true_bin"] != "hazardous"]
    rows.append(["Hazardous items in a wrong bin"] + [f"{sum(not x[f'{m}_ok'] for x in hz)} of {len(hz)}" for m in NAMES])
    rows.append(["Normal items in hazardous"] + [f"{sum(x[f'{m}_bin'] == 'hazardous' for x in normal)} of {len(normal)}" for m in NAMES])
    rows.append(["Average time"] + [f"{statistics.mean(x[f'{m}_seconds'] for x in t):.3f} s" for m in NAMES])
    rows.append(["Median time"] + [f"{statistics.median(x[f'{m}_seconds'] for x in t):.3f} s" for m in NAMES])
    rows.append(["Cost"] + [f"${sum(x[f'{m}_cost'] for x in t):.4f}" for m in NAMES])
    rows.append(["Photos sent to Claude"] + [sum(x[f"{m}_sent"] for x in t) for m in NAMES])
    return md([""] + list(NAMES.values()), rows)


def short_table(groups):
    return md(["Group", "Photos"] + list(NAMES.values()),
              [[name, len(g)] + [pct(sum(x[f"{m}_ok"] for x in g), len(g)) for m in NAMES] for name, g in groups if g])


def grid(t, m):
    cols = BINS + [c for c in ("none", "no answer") if any(x[f"{m}_bin"] == c for x in t)]
    shown = {"none": "\"empty\""}
    return f"**{NAMES[m]}**\n\n" + md(["True bin"] + [f"chose {shown.get(c, c)}" for c in cols], [
        [b] + [f"**{k}**" if c == b else k for c in cols
               for k in [sum(x["true_bin"] == b and x[f"{m}_bin"] == c for x in t)]] for b in BINS])


def wrong_items(t):
    rows = []
    for item in sorted({x["item"] for x in t}):
        g = [x for x in t if x["item"] == item]
        rows.append([item.replace("_", " "), g[0]["true_bin"], "knows" if g[0]["v2_knows_item"] == "1" else "new", len(g)]
                    + [sum(not x[f"{m}_ok"] for x in g) for m in NAMES])
    return rows


def chart(t):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, soft, gridc = "#191919", "#666666", "#e4e4e4"
    look = {"C80": "#00b894", "C99": "#00b894", "B": "#f47230", "A": "#257de0"}
    text = {"A": "A: v2 alone", "B": "B: Claude Haiku alone", "C99": "C: hybrid, 99% cutoff (main)", "C80": "C: hybrid, 80% cutoff"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": ink, "xtick.color": soft, "ytick.color": ink})
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for y, m in enumerate(look):
        k = sum(x[f"{m}_ok"] for x in t)
        lo, hi = (100 * v for v in old.wilson(k, len(t)))
        ax.barh(y, 100 * k / len(t), height=0.5, color=look[m])
        ax.plot([lo, hi], [y, y], color=ink, linewidth=1.8)
        ax.text(hi + 1, y, pct(k, len(t)), va="center", fontsize=11)
    ax.set_yticks(range(len(look)), [text[m] for m in look], fontsize=11)
    ax.set_xlim(0, 110)
    ax.set_xticks(range(0, 101, 20))
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(gridc)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=gridc, linewidth=0.8)
    ax.set_title("Real-life test: how often was the bin right?", loc="left", fontsize=14, weight="bold", pad=14)
    fig.text(0.01, 0.01, f"Black lines are 95% ranges. {len(t)} photos, not taken in my own bin.", fontsize=9, color=soft)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "chart_right_bin.png", dpi=170)


def main():
    t, retries = build()
    with open(OUT / "predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(t[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(t)
    pick = lambda **k: [x for x in t if all(x[a] == b for a, b in k.items())]
    clean, messy = pick(clean_photo="1"), pick(clean_photo="0")
    s = ["# Real-life test: all tables\n\nMade by `scripts/real400_score.py` from the saved answers.",
         f"## Main table: all {len(t)} photos\n\n" + main_table(t)]
    for title, g in (("Items v2 knows", pick(v2_knows_item="1")), ("Items v2 never learned", pick(v2_knows_item="0")),
                     ("Clean photos", clean), ("Not-clean photos", messy), ("Without debatable items", pick(debatable="0"))):
        s.append(f"## {title}: {len(g)} photos\n\n" + main_table(g))
    s.append("## Clean and not-clean photos inside each bin (right bin)\n\n" + short_table(
        [(f"{b}, {n}", [x for x in g if x["true_bin"] == b]) for b in BINS for n, g in (("clean", clean), ("not clean", messy))]))
    s.append("## By photo source (right bin)\n\n" + short_table([(k, pick(source=k)) for k in sorted({x["source"] for x in t})]))
    s.append("## By photo source, split by known and new items (right bin)\n\n" + short_table(
        [(f"{k}, {n}", pick(source=k, v2_knows_item=v)) for k in sorted({x["source"] for x in t})
         for v, n in (("1", "knows"), ("0", "new"))]))
    s.append("## True bin and chosen bin\n\n" + "\n\n".join(grid(t, m) for m in NAMES))
    rows = []
    for a, b in (("A", "B"), ("A", "C99"), ("B", "C99")):
        x, y = [r[f"{a}_ok"] for r in t], [r[f"{b}_ok"] for r in t]
        one, two, p = old.mcnemar(x, y)
        lo, hi = old.gain_range(x, y)
        rows.append([f"{NAMES[a]} vs {NAMES[b]}", one, two, f"{100 * (sum(y) - sum(x)) / len(t):+.1f}",
                     f"{100 * lo:+.1f} to {100 * hi:+.1f}", f"{p:.2g}"])
    s.append("## McNemar tests\n\n" + md(["Pair", "Only the first was right", "Only the second was right",
                                         "Change in points", "95% range", "p"], rows))
    rows = []
    for m in CUTS:
        g = [x for x in t if x[f"{m}_sent"]]
        rows.append([NAMES[m], len(g), sum(x["B_ok"] and not x["A_ok"] for x in g), sum(x["A_ok"] and not x["B_ok"] for x in g),
                     len(t) - len(g), sum(not x["A_ok"] for x in t if not x[f"{m}_sent"])])
    s.append("## What the hybrid did\n\n" + md(["Method", "Sent to Claude", "Fixed by Claude", "Made worse by Claude",
                                               "Kept from v2", "Kept but wrong"], rows))
    items = wrong_items(t)
    s.append("## Wrong answers for each kind of item\n\n" + md(
        ["Item", "True bin", "v2", "Photos"] + list(NAMES.values()), sorted(items, key=lambda r: -sum(r[4:7]))))
    s.append("## Claude's answers\n\n" + f"Status: {dict(collections.Counter(x['claude_status'] for x in t))}, retries: {retries}")
    (OUT / "tables.md").write_text("\n\n".join(s) + "\n")
    print("\n\n".join(s))
    chart(t)


if __name__ == "__main__":
    main()
