"""Try again, slowly, for second-round 9V and foam cup photos that failed to download."""
import collections, json, random, time
from real400_collect import CAND, fetch

rows = [json.loads(line) for line in open(CAND / "web2.jsonl")]
random.Random(400).shuffle(rows)
have = [json.loads(line) for line in open(CAND / "downloaded2.jsonl")]
ids, count = {r["source_id"] for r in have}, collections.Counter()
for r in rows:
    count[r["kind"]] += 1
    r["order"], r["path"] = count[r["kind"]], f"web/{r['kind']}/{r['source_id'].replace(':', '_')}.jpg"
    if r["kind"] in ("batteries_9v2", "foam_cups2") and r["source_id"] not in ids:
        body = fetch(r["thumb"], (0, 20))
        print(r["kind"], r["order"], r["title"], "ok" if body else "failed", flush=True)
        if body:
            (CAND / r["path"]).write_bytes(body)
            have.append(r)
        time.sleep(4)
with open(CAND / "downloaded2.jsonl", "w") as f:
    f.writelines(json.dumps(r) + "\n" for r in have)
