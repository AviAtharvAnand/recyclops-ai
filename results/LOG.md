# Project log

## 2026-12-30: Claude vs v2, setup and 10-photo trial

**Checks before starting**
- All 800 rows in `v2_predictions.csv` match a photo, and the bins agree with `bin_map.yaml`.
- Read Anthropic's current docs. Claude Haiku 5.5 costs $0.10 per million input tokens and $0.50 per million output tokens.
- Installed 6 packages in `.venv` (listed in `requirements.txt`).

**Script: `scripts/api_test.py`**
- Claude gets only the shrunken photo (640 px at most, no metadata) and the prompt in `api_vs_v2/prompt.txt`.
- Claude's effort setting is "medium", the normal setting for this model.
- v2's saved answers are the ones scored. v2 was run again only to measure its speed.

**A bug found and fixed**
- The first v2 timing run matched only 44 of 800 saved answers. The timing code freed the photo's memory too early, so v2 was reading garbage.
- After the fix, 12 runs in a row matched 800 of 800. v2 takes about 6 ms per photo on this PC (not on a Raspberry Pi).
- This happened before any photo was sent to Claude.

**Trial (10 photos, one random photo of each item)**
- Claude: 10 of 10 items right, no invalid answers, no retries.
- Time per photo: median 0.82 s, slowest 2.29 s.
- Cost: $0.00123. Estimate for all 800: about $0.10.
- Ten photos are too few to say which is better.

## 2026-12-30: Full run and scoring

- Got approval, then sent the other 790 photos to Claude. The prompt and settings were the same as in the trial, and the 10 trial answers were reused.
- All 800 answers were valid, with no refusals and no retries. Total cost for all 800: $0.097, worked out from the token counts.
- The scoring code was written while the run was going, before any full results were seen.
- Right bin: v2 86.9%, Claude 97.8%, hybrid 91.8%, v2 with the landfill rule 81.8%.
- Looked at the 18 photos where Claude chose the wrong bin. Some are hard to judge by eye. No labels were changed.
- The 80% cutoff is the main result. Other cutoffs are marked exploratory.
- Details: `api_vs_v2/summary.md`

## 2026-12-30: Exploratory rescore with a 99% cutoff

- Rescored the hybrid with `scripts/cutoff_99.py`, using only the saved answers. No API calls, $0.
- **Exploratory:** 99% was chosen after seeing the first results on these same photos. 80% stays the main result.
- Right bin: 99% hybrid 96.4%, 80% hybrid 91.8%, v2 86.9%, Claude 97.8%. The 99% hybrid sends 275 photos to Claude.
- v2 was at least 99% sure but had the wrong bin on 17 photos.
- Checked that the original result files did not change.
- Details: `api_vs_v2/cutoff_99/summary.md`

## 2026-12-30: real-life test, step 2 (collecting photos), waiting for review

No photo has been tested with v2 or Claude yet.

- **Picked 367 photos of 41 kinds:** recycling 86, compost 100, landfill 87, hazardous 94. 177 are items v2 knows, 190 are new.
- **Sources:** Wikimedia Commons 152, TACO 135, RealWaste 51, Open Food Facts 29. Details are in `real400/labels.csv`.
- **How photos were picked:** in a fixed random order for each kind, taking the first ones that follow the photo rules (`scripts/real400_pick.py`). Claude Code judged the photo rules by eye.
- **Fewer than planned:** foam cups 5 of 18, glass jars 5 of 15, steel food cans 4 of 8, 9V batteries 0 of 6. Not replaced with other items.
- **Sorted by eye:** RealWaste folders give the bin, but not always the exact item. 51 photos are marked `item_sorted_by_eye` for the review.
- **Copy check:** every pick was compared with 8,008 old images (v2's data and the earlier 800). Pairs scoring above 0.88 were checked by eye. Removed: 1 plastic bottle, 2 foam cups, and 3 food photos that showed, or might show, an object from the earlier 800.
- **Limit of the copy check:** in a test on known crops it scored 58 of 60 above 0.93, so a rare copy could still get through.
- **Known weakness:** most chip and snack bag photos show full, clean bags, and many battery photos are clean close-ups.

## 2027-01-01: real-life test, set frozen and 8-photo check

- Removed 18 unclear photos after the review, not replaced (`real400/rejected.csv`). 349 left: recycling 84, compost 88, landfill 83, hazardous 94.
- Added `clean_photo` before any test: 146 clean (recycling 9, compost 23, landfill 33, hazardous 81), 203 not clean. Most clean photos are hazardous, so the clean / not-clean comparison is mixed up with the bin.
- Froze the set with SHA-256 fingerprints and committed the labels, prompt and code on the branch `real400-test`. Not pushed.
- 8-photo check with photos from the first 800: all 8 answers valid, no retries, $0.00085. Estimate for all 349: about $0.04. This only checks that the code works.
- None of the 349 photos has been shown to v2 or the Claude API yet.

## 2027-01-01: real-life test, full run and scoring

- Got approval, then ran v2 and Claude Haiku on all 349 frozen photos with the same prompt as the 8-photo check.
- All 349 Claude answers were valid, no retries, $0.0446.
- The scoring code was written during the run, before any of its answers were seen.
- Right bin: v2 65.6%, Claude 91.7%, 99% hybrid (main) 88.3%, 80% hybrid 80.5%.
- Looked at the 29 photos Claude got wrong. No labels, prompt or rules were changed.
- Details: `real400/summary.md`

## 2027-01-01: Raspberry Pi version (`pi/`), new prompt NOT TESTED YET

- Wrote a program for the Pi: Claude Haiku picks the bin, v2 is the backup, the LED shows it. Same model, effort, photo size and answer format as the 349-photo test.
- **The prompt is a new version (`pi/claude_prompt.txt`) and has not been tested on a photo set.** The scores from the 349-photo test belong to the old prompt (`real400/prompt.txt`), not to this one.
- Changes: "pressurized spray cans" added to hazardous, and a fifth answer, "nothing". Because of the fifth answer, the last paragraph now says "answer" instead of "bin".
- "Pressurized spray cans" was added after seeing the results, so the 349 photos can't be used as a fair test of this prompt.
- Tested on the PC with pretend parts. Then 3 real calls with old photos (a bottle, a spray can, an empty surface): all as expected, $0.000323 in total. This only checks that the code works.
- Not run on the real Pi yet.
