# Locked rules for the real-life test

Written on 2026-12-30, before any photo was collected or any method was run. Uses Southern Nevada rules.

**Methods (bins only)**
- A: v2 alone, using `bin_map.yaml`. "Empty" counts as wrong.
- B: Claude Haiku (`claude-haiku-5-5`) alone.
- C: hybrid. v2 if it is at least 99% sure, otherwise Claude. This is the main hybrid. The 80% version is also reported.

**Photos**
- Up to 100 per bin, and at most 20 of one kind of item. If good photos run out, use fewer. Never swap in easier items or loosen the rules.
- One main item per photo. No clean product photos, no repeats of the same object, no recognizable faces.
- Dirty recyclables count as rinsed. Containers still full of food are left out.
- TACO photos are cropped around TACO's own box, with the same margin every time.
- No photo used in v2's data or in the earlier 800, not even a different crop of it. Checked by photo ID and by image.
- Labels come from the photo's source and my review. v2, the Claude API and an AI's look at a photo never decide a label.
- Photos are never picked by how easy they look for an AI.

**Scoring**
- Debatable items stay in. A second score is reported without them.
- Scores are also reported by photo source, because "new" and "known" items come from different sources.
- The Claude prompt describes the bins in general terms and does not list the test items.

**Added on 2027-01-01, after the review and before any test**
- 18 photos with an unclear item or label were removed and not replaced (`rejected.csv`). 349 are left: recycling 84, compost 88, landfill 83, hazardous 94.
- `clean_photo` in `labels.csv` is 1 when the item looks full, new, clean or neatly posed, like a shop or product photo. It is 0 when the item looks used up, dirty, crushed, torn, broken or thrown away, or the scene is messy. Claude Code decided this by eye. It is not changed after seeing results.
- Scores are also reported for clean and not-clean photos separately.
- The average of the 4 bin scores is also reported, with each bin counting equally.
- The set is frozen. `frozen_sha256.csv` holds the fingerprint of every photo and of `labels.csv`.
- Sideways phone photos are turned upright for both v2 and Claude.
