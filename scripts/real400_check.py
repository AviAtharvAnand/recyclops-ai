"""Compare every picked photo with v2's data and the earlier 800. Scores are kept, so new picks are quick to add."""
import json
import sys

import numpy as np

import real400_dupes as D
import real400_pick as P

SCORES = P.CAND / "copy_scores.json"


def main():
    done = json.load(open(SCORES)) if SCORES.exists() else {}
    todo = [f for f in dict.fromkeys(r["file"] for r in P.picks()) if f not in done]
    old = np.load(P.CAND / "old_index.npz", allow_pickle=True)
    pics, files, hashed = old["pics"].astype(np.float32), old["files"], np.load(P.CAND / "old_hashes.npy")
    for i in range(0, len(todo), 40):
        part = todo[i:i + 40]
        score, who = D.nearest(np.stack([D.small(f) for f in part]), pics, hashed)
        done.update({f: [round(float(s), 3), str(files[w])] for f, s, w in zip(part, score, who)})
        json.dump(done, open(SCORES, "w"))
        print(i + len(part), "of", len(todo), flush=True)


if __name__ == "__main__":
    sys.exit(main())
