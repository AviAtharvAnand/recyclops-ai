"""EXPLORATORY: rescore the hybrid with a 99% cutoff, using only saved answers.

Never calls the API, so it is free. Reads results/api_vs_v2/predictions.csv and
writes new files in results/api_vs_v2/cutoff_99/. Run from the repo folder:
  .venv/bin/python scripts/cutoff_99.py
"""
import csv
import statistics

from api_test import CLASSES, OUT, gain_range, mcnemar, wilson

NEW = OUT / "cutoff_99"
NAMES = {"A": "v2 alone", "H80": "hybrid 80% (main result)",
         "H99": "hybrid 99% (exploratory)", "B": "Claude alone"}
CUTOFFS = {"H80": 0.80, "H99": 0.99}


def save(name, header, rows):
    with open(NEW / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    NEW.mkdir(exist_ok=True)
    with open(OUT / "predictions.csv", newline="") as f:
        data = list(csv.DictReader(f))
    assert len(data) == 800

    table = []
    for d in data:
        conf = float(d["A_conf"])
        t = {"file": d["file"], "true_bin": d["true_bin"], "true_item": d["true_item"],
             "A_conf": conf, "B_conf": d["B_conf"]}
        for m in NAMES:
            asked = m == "B" or (m in CUTOFFS and conf < CUTOFFS[m])
            src = "B" if asked else "A"
            t[f"{m}_item"], t[f"{m}_bin"] = d[f"{src}_item"], d[f"{src}_bin"]
            t[f"{m}_item_ok"] = t[f"{m}_item"] == t["true_item"]
            t[f"{m}_bin_ok"] = t[f"{m}_bin"] == t["true_bin"]
            v2_time = 0 if m == "B" else float(d["A_seconds"])
            t[f"{m}_seconds"] = round(v2_time + (float(d["B_seconds"]) if asked else 0), 5)
            t[f"{m}_cost_usd"] = float(d["B_cost_usd"]) if asked else 0
            t[f"{m}_asked_claude"] = asked
        # The 80% hybrid must match the original main result exactly.
        assert t["H80_item"] == d["C_item"] and t["H80_bin"] == d["C_bin"]
        table.append(t)
    save("predictions_99.csv", list(table[0]), [t.values() for t in table])

    out = []

    def share(section, measure, m, oks):
        k, n = sum(oks), len(oks)
        lo, hi = wilson(k, n)
        out.append([section, measure, NAMES[m], f"{100 * k / n:.1f}%", k, n, f"{100 * lo:.1f}%", f"{100 * hi:.1f}%"])

    items = [i for i in CLASSES if any(t["true_item"] == i for t in table)]
    danger = [t for t in table if t["true_bin"] == "hazardous"]
    normal = [t for t in table if t["true_bin"] != "hazardous"]
    for m in NAMES:
        for kind in ("bin", "item"):
            share("overall", f"right {kind}", m, [t[f"{m}_{kind}_ok"] for t in table])
            for i in items:
                share("by item", f"{i}: right {kind}", m,
                      [t[f"{m}_{kind}_ok"] for t in table if t["true_item"] == i])
        share("safety", "batteries and bulbs in a wrong bin", m, [not t[f"{m}_bin_ok"] for t in danger])
        share("safety", "batteries and bulbs in landfill", m, [t[f"{m}_bin"] == "landfill" for t in danger])
        share("safety", "normal items in hazardous", m, [t[f"{m}_bin"] == "hazardous" for t in normal])
        secs = [t[f"{m}_seconds"] for t in table]
        for label, value in [("average", statistics.mean(secs)), ("median", statistics.median(secs)), ("slowest", max(secs))]:
            out.append(["speed", f"{label} seconds per photo", NAMES[m], f"{value:.4f}", "", "", "", ""])
        out.append(["cost", "photos sent to Claude", NAMES[m], sum(t[f"{m}_asked_claude"] for t in table), "", 800, "", ""])
        out.append(["cost", "API dollars for 800 photos", NAMES[m], f"{sum(t[f'{m}_cost_usd'] for t in table):.4f}", "", "", "", ""])

    asked = [t for t in table if t["H99_asked_claude"]]
    for kind in ("bin", "item"):
        a, c = [t[f"A_{kind}_ok"] for t in asked], [t[f"B_{kind}_ok"] for t in asked]
        for label, n in [("fixed by Claude", sum(y and not x for x, y in zip(a, c))),
                         ("made worse by Claude", sum(x and not y for x, y in zip(a, c))),
                         ("right both ways", sum(x and y for x, y in zip(a, c))),
                         ("wrong both ways", sum(not x and not y for x, y in zip(a, c)))]:
            out.append(["99% hybrid", f"{kind}: {label}", NAMES["H99"], n, n, len(asked), "", ""])

    for kind in ("bin", "item"):
        for other in ("A", "B", "H80"):
            first, second = ([t[f"{m}_{kind}_ok"] for t in table] for m in (other, "H99"))
            one, two, p = mcnemar(first, second)
            lo, hi = gain_range(first, second)
            who = f"{NAMES[other]} vs {NAMES['H99']}"
            out.append(["McNemar (exploratory)", f"right {kind}: change in points", who,
                        f"{100 * (sum(second) - sum(first)) / 800:+.1f}", "", 800, f"{100 * lo:+.1f}", f"{100 * hi:+.1f}"])
            out.append(["McNemar (exploratory)", f"right {kind}: only first right / only second right", who, f"{one} / {two}", "", "", "", ""])
            out.append(["McNemar (exploratory)", f"right {kind}: p", who, f"{p:.2g}", "", "", "", ""])
    save("summary_99.csv", ["section", "measure", "method", "value", "count", "out_of", "low_95", "high_95"], out)

    # "Wrong" means the wrong bin or the wrong item; the last column tells them apart.
    wrong = [t for t in table if not t["H99_asked_claude"] and not t["A_item_ok"]]
    wrong.sort(key=lambda t: (t["A_bin_ok"], t["true_item"], t["file"]))
    save("sure_but_wrong_99.csv",
         ["file", "true_item", "true_bin", "v2_item", "v2_bin", "v2_conf", "claude_item", "claude_bin", "mistake"],
         [[t["file"], t["true_item"], t["true_bin"], t["A_item"], t["A_bin"], t["A_conf"], t["B_item"], t["B_bin"],
           "wrong item, right bin" if t["A_bin_ok"] else "wrong bin"] for t in wrong])

    for line in out:
        if line[0] != "by item":
            print(" | ".join(str(x) for x in line).rstrip(" |"))
    print("\nright bin / right item by item:", *NAMES.values(), sep=" | ")
    for i in items:
        g = [t for t in table if t["true_item"] == i]
        print(i, len(g), *(f"{100 * sum(t[f'{m}_bin_ok'] for t in g) / len(g):.1f} / "
                           f"{100 * sum(t[f'{m}_item_ok'] for t in g) / len(g):.1f}" for m in NAMES), sep=" | ")
    print("\nv2 at least 99% sure:", 800 - len(asked), "photos; wrong:")
    for t in wrong:
        print(t["file"], t["A_item"], t["A_conf"], "Claude:", t["B_item"], "BIN OK" if t["A_bin_ok"] else "")
    print("confidence 0.985 to 0.995:", sorted(t["A_conf"] for t in table if 0.985 <= t["A_conf"] < 0.995))
    draw(table)


def draw(table):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, soft, grid = "#191919", "#666666", "#e4e4e4"
    colors = {"A": "#257de0", "H80": "#00b894", "H99": "#00b894", "B": "#f47230"}
    labels = {"A": "v2 alone", "H80": "Hybrid, 80% cutoff\n(main result)",
              "H99": "Hybrid, 99% cutoff\n(exploratory)", "B": "Claude alone"}
    order = ["B", "H99", "H80", "A"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": ink})
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, width_ratios=[1.5, 1])
    for y, m in enumerate(order):
        style = dict(height=0.5, color=colors[m], edgecolor="white", linewidth=0,
                     hatch="//" if m == "H99" else None)
        k = sum(t[f"{m}_bin_ok"] for t in table)
        lo, hi = (100 * v for v in wilson(k, 800))
        axes[0].barh(y, k / 8, **style)
        axes[0].plot([lo, hi], [y, y], color=ink, linewidth=1.8)
        axes[0].text(hi + 1.5, y, f"{k / 8:.1f}%", va="center", fontsize=11)
        sent = sum(t[f"{m}_asked_claude"] for t in table)
        axes[1].barh(y, sent, **style)
        axes[1].text(sent + 15, y, str(sent), va="center", fontsize=11)
    axes[0].set_yticks(range(4), [labels[m] for m in order], fontsize=11)
    axes[0].set_xlim(0, 114)
    axes[0].set_xticks(range(0, 101, 20), [f"{v}%" for v in range(0, 101, 20)])
    axes[1].set_xlim(0, 920)
    axes[1].set_xticks(range(0, 801, 200))
    axes[0].set_title("Right bin", loc="left", fontsize=12)
    axes[1].set_title("Photos sent to Claude (of 800)", loc="left", fontsize=12)
    for ax in axes:
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(grid)
        ax.tick_params(length=0, colors=soft)
        ax.tick_params(axis="y", labelcolor=ink)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=grid, linewidth=0.8)
    fig.suptitle("Asking Claude more often: how much does it help?", x=0.01, ha="left", fontsize=14, weight="bold")
    fig.text(0.01, 0.01, "Black lines are 95% ranges. Striped = exploratory: the 99% cutoff was chosen after seeing "
             "results on these same photos.", fontsize=9, color=soft)
    fig.tight_layout(rect=(0, 0.04, 1, 0.98))
    fig.savefig(NEW / "chart_cutoff_99.png", dpi=170)


if __name__ == "__main__":
    main()
