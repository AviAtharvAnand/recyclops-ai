# Real-life test: v2, Claude and the hybrid

## Short summary

- **Claude won.** It picked the right bin for **91.7%** of 349 photos.
- **The main hybrid (99%) came second with 88.3%.** It was much better than v2 alone, but a little worse than Claude alone.
- **My v2 model got 65.6%.** On the first test it got 86.9%, so these photos were much harder for it.
- **v2 missed about half of the hazardous items** (49 of 94). Claude missed 3 and the 99% hybrid missed 10.
- **v2 was weakest on items it never learned:** 54.4% right, compared with 77.8% on items it knows.
- **v2 is far faster and free.** It took about 0.01 seconds per photo. Claude took about 1 second and cost $0.045 for all 349 photos.

![Right bin for each method](chart_right_bin.png)

## What I compared

- **A: my v2 model**, using `bin_map.yaml`.
- **B: Claude Haiku** (`claude-haiku-5-5`), using written bin rules (`prompt.txt`).
- **C: hybrid.** It uses v2 when v2 is at least 99% sure, and Claude otherwise. I also scored an 80% version.

The bins follow Southern Nevada rules. The photos, labels, prompt and rules were fixed before the test. They were not changed after seeing results.

## Main results

|  | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|
| **Right bin** | **65.6%** (229/349) | **91.7%** (320/349) | **88.3%** (308/349) | **80.5%** (281/349) |
| 95% range | 60.5 to 70.4% | 88.3 to 94.2% | 84.5 to 91.2% | 76.0 to 84.3% |
| Recycling (84) | 83.3% | 84.5% | 85.7% | 86.9% |
| Compost (88) | 79.5% | 93.2% | 93.2% | 88.6% |
| Landfill (83) | 53.0% | 91.6% | 84.3% | 74.7% |
| Hazardous (94) | 47.9% | 96.8% | 89.4% | 72.3% |
| Average of the 4 bin scores | 65.9% | 91.5% | 88.1% | 80.6% |
| Hazardous items in a wrong bin | 49 of 94 | 3 of 94 | 10 of 94 | 26 of 94 |
| Normal items in hazardous | 8 of 255 | 1 of 255 | 3 of 255 | 4 of 255 |
| Average time | 0.015 s | 1.100 s | 0.744 s | 0.328 s |
| Median time | 0.011 s | 0.970 s | 0.755 s | 0.013 s |
| Cost | $0.0000 | $0.0446 | $0.0297 | $0.0127 |
| Photos sent to Claude | 0 | 349 | 221 | 99 |

A "95% range" shows how much a score could move just from the luck of which photos were picked. The four bins are not the same size, so the average of the 4 bin scores counts each bin equally.

## Could the differences just be luck?

The McNemar test looks only at photos where one method was right and the other was wrong. A small p means luck is an unlikely reason.

| Pair | Only the first was right | Only the second was right | Change in points | 95% range | p |
|---|---|---|---|---|---|
| A: v2 vs B: Claude | 12 | 103 | +26.1 | +20.6 to +31.5 | 3.4e-19 |
| A: v2 vs C: hybrid 99% | 9 | 88 | +22.6 | +17.5 to +27.8 | 2e-17 |
| B: Claude vs C: hybrid 99% | 15 | 3 | -3.4 | -5.7 to -1.1 | 0.0075 |

- Claude and the 99% hybrid were both clearly better than v2. For example, 3.4e-19 means 0.00...034, with 18 zeros after the point.
- Claude was also better than the 99% hybrid, but only by 3.4 points.

## Did the hybrid help?

It helped v2 a lot, but it did not beat Claude.

| Method | Sent to Claude | Fixed by Claude | Made worse by Claude | Kept from v2 | Kept but wrong |
|---|---|---|---|---|---|
| C: hybrid 99% | 221 | 88 | 9 | 128 | 17 |
| C: hybrid 80% | 99 | 52 | 0 | 250 | 60 |

v2 was at least 99% sure on 128 photos, and 17 of those were wrong. Claude was right on 123 of the same 128 photos, and v2 on 111. So being very sure did not always mean v2 was right. The 99% hybrid still sent 221 of 349 photos to Claude, so it saved only about a third of the cost.

## Items v2 knows and items it never learned

**Items v2 knows (167 photos)**

|  | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|
| **Right bin** | **77.8%** (130/167) | **91.0%** (152/167) | **89.8%** (150/167) | **86.8%** (145/167) |
| 95% range | 71.0 to 83.5% | 85.7 to 94.5% | 84.3 to 93.5% | 80.9 to 91.1% |
| Recycling (46) | 87.0% | 80.4% | 82.6% | 87.0% |
| Compost (41) | 80.5% | 90.2% | 92.7% | 87.8% |
| Landfill (36) | 88.9% | 97.2% | 97.2% | 94.4% |
| Hazardous (44) | 56.8% | 97.7% | 88.6% | 79.5% |
| Average of the 4 bin scores | 78.3% | 91.4% | 90.3% | 87.2% |
| Hazardous items in a wrong bin | 19 of 44 | 1 of 44 | 5 of 44 | 9 of 44 |
| Normal items in hazardous | 4 of 123 | 1 of 123 | 2 of 123 | 2 of 123 |

**Items v2 never learned (182 photos)**

|  | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|
| **Right bin** | **54.4%** (99/182) | **92.3%** (168/182) | **86.8%** (158/182) | **74.7%** (136/182) |
| 95% range | 47.1 to 61.5% | 87.5 to 95.4% | 81.1 to 91.0% | 67.9 to 80.5% |
| Recycling (38) | 78.9% | 89.5% | 89.5% | 86.8% |
| Compost (47) | 78.7% | 95.7% | 93.6% | 89.4% |
| Landfill (47) | 25.5% | 87.2% | 74.5% | 59.6% |
| Hazardous (50) | 40.0% | 96.0% | 90.0% | 66.0% |
| Average of the 4 bin scores | 55.8% | 92.1% | 86.9% | 75.4% |
| Hazardous items in a wrong bin | 30 of 50 | 2 of 50 | 5 of 50 | 17 of 50 |
| Normal items in hazardous | 4 of 132 | 0 of 132 | 1 of 132 | 2 of 132 |

v2 can only answer with the 11 classes it learned. For a new item like a phone, it is only right if it picks a class that happens to go in the same bin.

The known and new items also come from different photo sources, so part of this gap could come from the photo style. The next table helps to check that.

## By photo source (right bin)

| Group | Photos | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|---|
| RealWaste, knows | 24 | 83.3% | 87.5% | 95.8% | 87.5% |
| RealWaste, new | 27 | 81.5% | 96.3% | 96.3% | 96.3% |
| TACO, knows | 44 | 81.8% | 77.3% | 79.5% | 84.1% |
| TACO, new | 82 | 45.1% | 86.6% | 79.3% | 69.5% |
| Web (Open Food Facts), knows | 29 | 96.6% | 100.0% | 100.0% | 100.0% |
| Web (Wikimedia Commons), knows | 70 | 65.7% | 97.1% | 90.0% | 82.9% |
| Web (Wikimedia Commons), new | 73 | 54.8% | 97.3% | 91.8% | 72.6% |

- In TACO (litter photos), v2 dropped from 81.8% on known items to 45.1% on new ones. That gap is inside one source, so photo style alone does not explain it.
- In RealWaste, v2 did about the same on both. The new items there are all plants and yard waste.
- On known items in TACO, v2 did slightly better than Claude (36 and 34 of 44). That is too few photos to say v2 is really better there.

## Clean and not-clean photos

| Group | Photos | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|---|
| recycling, clean | 9 | 88.9% | 100.0% | 100.0% | 88.9% |
| recycling, not clean | 75 | 82.7% | 82.7% | 84.0% | 86.7% |
| compost, clean | 23 | 87.0% | 100.0% | 95.7% | 87.0% |
| compost, not clean | 65 | 76.9% | 90.8% | 92.3% | 89.2% |
| landfill, clean | 33 | 93.9% | 100.0% | 100.0% | 100.0% |
| landfill, not clean | 50 | 26.0% | 86.0% | 74.0% | 58.0% |
| hazardous, clean | 81 | 48.1% | 97.5% | 90.1% | 74.1% |
| hazardous, not clean | 13 | 46.2% | 92.3% | 84.6% | 61.5% |

Overall, Claude got 98.6% of clean photos and 86.7% of not-clean ones. v2 got 67.1% and 64.5%. Most clean photos are hazardous (81 of 146), so the overall numbers mix up cleanness and bin. Comparing inside one bin is fairer, but some of those groups are very small. In landfill, the clean photos are nearly all chip and snack bags, which v2 knows.

## Without the debatable items (259 photos)

Some items could be argued about, such as plastic food tubs, tissues and phones. Without them, the order stays the same.

|  | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|
| **Right bin** | **71.0%** (184/259) | **92.7%** (240/259) | **88.8%** (230/259) | **84.9%** (220/259) |
| 95% range | 65.2 to 76.2% | 88.8 to 95.3% | 84.4 to 92.1% | 80.1 to 88.8% |
| Recycling (70) | 87.1% | 87.1% | 88.6% | 90.0% |
| Compost (65) | 83.1% | 96.9% | 95.4% | 92.3% |
| Landfill (74) | 55.4% | 90.5% | 83.8% | 77.0% |
| Hazardous (50) | 56.0% | 98.0% | 88.0% | 80.0% |
| Average of the 4 bin scores | 70.4% | 93.2% | 88.9% | 84.8% |
| Hazardous items in a wrong bin | 22 of 50 | 1 of 50 | 6 of 50 | 10 of 50 |
| Normal items in hazardous | 8 of 209 | 1 of 209 | 3 of 209 | 4 of 209 |

## Which items went wrong most often?

These are the 12 kinds with the most wrong answers from A, B and the 99% hybrid added together. All 41 kinds are in `tables.md`.

| Item | True bin | v2 | Photos | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|---|---|---|
| aerosol cans | hazardous | new | 10 | 8 | 2 | 3 | 7 |
| plastic food tubs | recycling | new | 14 | 5 | 4 | 4 | 4 |
| plastic straws | landfill | new | 8 | 7 | 2 | 3 | 5 |
| aluminum drink cans | recycling | knows | 10 | 3 | 4 | 4 | 3 |
| paper coffee cups | landfill | new | 8 | 6 | 2 | 3 | 3 |
| plastic utensils | landfill | new | 8 | 8 | 0 | 3 | 4 |
| foam food boxes | landfill | new | 7 | 6 | 2 | 2 | 2 |
| batteries button | hazardous | knows | 6 | 6 | 0 | 2 | 4 |
| napkins tissues | compost | knows | 6 | 3 | 3 | 2 | 2 |
| plastic shopping bags | landfill | new | 9 | 6 | 0 | 1 | 4 |
| batteries aa aaa c d | hazardous | knows | 12 | 5 | 0 | 1 | 2 |
| paint cans | hazardous | new | 8 | 5 | 0 | 1 | 4 |

- **v2** got all 6 button batteries and all 8 plastic utensils wrong. It put 33 hazardous items in recycling.
- **Claude** had the most trouble with crushed drink cans (4 of 10) and plastic food tubs (4 of 14). Its most common mistake was putting recycling in landfill (12 photos).
- **Spray cans:** v2 got 8 of 10 wrong and Claude got 2 of 10 wrong.

## True bin and chosen bin

Each row is the true bin. Bold numbers are right answers.

**A: v2**

| True bin | chose recycling | chose compost | chose landfill | chose hazardous |
|---|---|---|---|---|
| recycling | **70** | 6 | 4 | 4 |
| compost | 14 | **70** | 2 | 2 |
| landfill | 26 | 11 | **44** | 2 |
| hazardous | 33 | 9 | 7 | **45** |

**B: Claude**

| True bin | chose recycling | chose compost | chose landfill | chose hazardous |
|---|---|---|---|---|
| recycling | **71** | 0 | 12 | 1 |
| compost | 1 | **82** | 5 | 0 |
| landfill | 2 | 5 | **76** | 0 |
| hazardous | 3 | 0 | 0 | **91** |

**C: hybrid 99%**

| True bin | chose recycling | chose compost | chose landfill | chose hazardous |
|---|---|---|---|---|
| recycling | **72** | 1 | 10 | 1 |
| compost | 3 | **82** | 2 | 1 |
| landfill | 6 | 6 | **70** | 1 |
| hazardous | 9 | 1 | 0 | **84** |

**C: hybrid 80%**

| True bin | chose recycling | chose compost | chose landfill | chose hazardous |
|---|---|---|---|---|
| recycling | **73** | 3 | 6 | 2 |
| compost | 7 | **78** | 2 | 1 |
| landfill | 13 | 7 | **62** | 1 |
| hazardous | 18 | 4 | 4 | **68** |

## Was the comparison fair?

- **Claude gets written bin rules in its prompt. v2 doesn't, because it can only use `bin_map.yaml`.**
- **The prompt was written by Claude Code, which already knew the kinds of items in the test.** That could have helped Claude, even though the prompt does not list the items.
- **The prompt uses general rules and doesn't mention spray cans,** so mistakes on those may come from the missing rule.
- Claude Code also picked the photos that followed the photo rules and decided which ones were "clean".
- Many photos are public web photos. Claude could have seen some of them in its training. I can't check that.

## About the labels

Labels came from the photo sources. Claude Code sorted some items by eye. Another Claude chat flagged 18 unclear photos, and I decided to remove them. No person checked all the remaining photos one by one.

Some labels could still be wrong. That could change the scores a little.

## What this test does NOT prove

- **It does not show how well any method works in my own bin.** These are photos from the web and from other people's collections, not from my camera.
- **It says little about rare items.** There are only a few foam cups (4), glass jars (5) and steel cans (4), and no 9V batteries.
- **It is not fully "real life".** 146 of the 349 photos look clean or neatly posed.
- **It is only about Southern Nevada rules.** Other places sort some items differently.
- **It does not show the speed on a Raspberry Pi.** v2 was timed on my PC. Claude's time also depends on the internet.
- **It is about these versions only:** this v2 model, this Claude model and this prompt.

## Files

- `tables.md`: every table, including the full versions of the shorter ones here
- `predictions.csv`: every answer for every photo
- `labels.csv`, `rejected.csv`, `frozen_sha256.csv`: the photos, the removed photos and the fingerprints
- `prompt.txt`, `rules.md`: the exact prompt and the locked rules
