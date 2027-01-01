# What if the hybrid asked Claude more often? (exploratory)

**The 99% hybrid picked the right bin for 96.4% of the 800 photos. That beats the 80% hybrid (91.8%) and comes close to Claude alone (97.8%), while asking Claude about only a third of the photos.**

**This result is exploratory.** I chose the 99% cutoff after seeing the first results on these same photos, so its score may be too good. The 80% cutoff is still my main result. A fair test of 99% needs new photos.

No new photos were sent to Claude. This uses the answers saved from the first run.

![Right bin and photos sent to Claude](chart_cutoff_99.png)

## Side by side

| | v2 alone | Hybrid 80% (main) | Hybrid 99% (exploratory) | Claude alone |
|---|---|---|---|---|
| **Right bin** | 86.9% | 91.8% | 96.4% | **97.8%** |
| 95% range | 84.4 to 89.0% | 89.6 to 93.5% | 94.8 to 97.5% | 96.5 to 98.6% |
| **Right item** | 85.2% | 90.9% | 96.0% | **97.6%** |
| 95% range | 82.6 to 87.5% | 88.7 to 92.7% | 94.4 to 97.2% | 96.3 to 98.5% |
| Batteries and bulbs in a wrong bin (of 200) | 37 | 17 | 4 | **0** |
| ...of those, in landfill | 1 | **0** | **0** | **0** |
| Normal items put in hazardous (of 600) | 11 | 5 | 3 | **0** |
| Average time per photo | **0.006 s** | 0.110 s | 0.293 s | 0.789 s |
| Median time per photo | **0.006 s** | 0.006 s | 0.007 s | 0.676 s |
| Slowest photo | **0.015 s** | 1.990 s | 2.125 s | 2.742 s |
| Photos sent to Claude | **0** | 96 | 275 | 800 |
| API cost for 800 photos | **$0** | $0.012 | $0.035 | $0.097 |

The hybrids' median times look tiny because most photos never go to Claude. The average is a fairer picture of their speed.

## What Claude changed in the 99% hybrid

v2 was less than 99% sure about 275 photos, so those used Claude's answer. For the right bin:

- **83 fixed:** v2 was wrong and Claude was right.
- **7 made worse:** v2 was right and Claude was wrong.
- **185 no change:** 180 were right both ways and 5 were wrong both ways.

For the right item, Claude fixed 93 and made 7 worse.

## Could the differences be luck?

These are McNemar tests on the right bin. They are exploratory too.

| 99% hybrid compared with | Only the other was right | Only the 99% hybrid was right | Difference (95% range) | p-value |
|---|---|---|---|---|
| v2 alone | 7 | 83 | 9.5 points better (7.4 to 11.8) | less than 0.001 |
| Hybrid 80% | 4 | 41 | 4.6 points better (3.0 to 6.2) | less than 0.001 |
| Claude alone | 17 | 6 | 1.4 points worse (0.2 to 2.6) | 0.035 |

The first two gaps are very unlikely to be luck. The gap to Claude is small, and its evidence is weaker: 0.035 is only a little under the usual 0.05 line. The tests for the right item point the same way (the p-value against Claude is 0.019).

## Photos where v2 was sure but wrong

v2 was at least 99% sure on 525 photos. It had the wrong bin for 17 of them, and the right bin but the wrong item for 3 more. The hybrid never asks Claude about these. Claude had the right answer for all 20.

| Photo | True item | v2 said | v2 was this sure | Mistake |
|---|---|---|---|---|
| `hazardous/battery_067.jpg` | battery | aluminum can | 100.00% | wrong bin |
| `hazardous/battery_071.jpg` | battery | food scraps | 99.99% | wrong bin |
| `landfill/chip_bag_014.jpg` | chip bag | paper | 99.84% | wrong bin |
| `hazardous/light_bulb_085.jpg` | light bulb | plastic bottle | 99.77% | wrong bin |
| `hazardous/light_bulb_098.jpg` | light bulb | aluminum can | 99.98% | wrong bin |
| `recycling/paper_025.jpg` | paper | chip bag | 99.77% | wrong bin |
| `recycling/paper_026.jpg` | paper | chip bag | 99.05% | wrong bin |
| `recycling/paper_029.jpg` | paper | battery | 99.74% | wrong bin |
| `recycling/paper_035.jpg` | paper | battery | 99.92% | wrong bin |
| `recycling/paper_041.jpg` | paper | tissue | 99.86% | wrong bin |
| `recycling/paper_042.jpg` | paper | battery | 99.89% | wrong bin |
| `compost/tissue_001.jpg` | tissue | paper | 99.97% | wrong bin |
| `compost/tissue_005.jpg` | tissue | paper | 99.40% | wrong bin |
| `compost/tissue_006.jpg` | tissue | paper | 99.79% | wrong bin |
| `compost/tissue_007.jpg` | tissue | paper | 99.48% | wrong bin |
| `compost/tissue_010.jpg` | tissue | paper | 99.90% | wrong bin |
| `compost/tissue_031.jpg` | tissue | paper | 100.00% | wrong bin |
| `recycling/cardboard_022.jpg` | cardboard | paper | 99.99% | wrong item, right bin |
| `recycling/cardboard_023.jpg` | cardboard | paper | 99.68% | wrong item, right bin |
| `recycling/cardboard_036.jpg` | cardboard | paper | 100.00% | wrong item, right bin |

The main patterns are tissue called paper (6 photos), and paper called something else (6 photos, 3 of them called battery). Raising the cutoff cannot fix a photo where v2 is almost 100% sure. Better training photos might.

## Results for each item

Each box shows the score, then its 95% range.

### Right bin

| Item (photos) | v2 alone | Hybrid 80% (main) | Hybrid 99% (exploratory) | Claude alone |
|---|---|---|---|---|
| plastic bottle (50) | 96.0% (86.5 to 98.9%) | 100.0% (92.9 to 100.0%) | 100.0% (92.9 to 100.0%) | 100.0% (92.9 to 100.0%) |
| aluminum can (50) | 98.0% (89.5 to 99.6%) | 100.0% (92.9 to 100.0%) | 100.0% (92.9 to 100.0%) | 100.0% (92.9 to 100.0%) |
| paper (50) | 62.0% (48.2 to 74.1%) | 74.0% (60.4 to 84.1%) | 86.0% (73.8 to 93.0%) | 94.0% (83.8 to 97.9%) |
| cardboard (50) | 78.0% (64.8 to 87.2%) | 84.0% (71.5 to 91.7%) | 98.0% (89.5 to 99.6%) | 98.0% (89.5 to 99.6%) |
| food scraps (166) | 95.2% (90.8 to 97.5%) | 97.6% (94.0 to 99.1%) | 97.0% (93.1 to 98.7%) | 94.6% (90.0 to 97.1%) |
| tissue (34) | 50.0% (34.1 to 65.9%) | 55.9% (39.5 to 71.1%) | 73.5% (56.9 to 85.4%) | 91.2% (77.0 to 97.0%) |
| chip bag (172) | 97.7% (94.2 to 99.1%) | 98.3% (95.0 to 99.4%) | 98.8% (95.9 to 99.7%) | 99.4% (96.8 to 99.9%) |
| foam cup (28) | 78.6% (60.5 to 89.8%) | 78.6% (60.5 to 89.8%) | 96.4% (82.3 to 99.4%) | 96.4% (82.3 to 99.4%) |
| battery (100) | 76.0% (66.8 to 83.3%) | 88.0% (80.2 to 93.0%) | 98.0% (93.0 to 99.4%) | 100.0% (96.3 to 100.0%) |
| light bulb (100) | 87.0% (79.0 to 92.2%) | 95.0% (88.8 to 97.8%) | 98.0% (93.0 to 99.4%) | 100.0% (96.3 to 100.0%) |

### Right item

| Item (photos) | v2 alone | Hybrid 80% (main) | Hybrid 99% (exploratory) | Claude alone |
|---|---|---|---|---|
| plastic bottle (50) | 96.0% (86.5 to 98.9%) | 100.0% (92.9 to 100.0%) | 100.0% (92.9 to 100.0%) | 100.0% (92.9 to 100.0%) |
| aluminum can (50) | 98.0% (89.5 to 99.6%) | 100.0% (92.9 to 100.0%) | 100.0% (92.9 to 100.0%) | 100.0% (92.9 to 100.0%) |
| paper (50) | 60.0% (46.2 to 72.4%) | 72.0% (58.3 to 82.5%) | 86.0% (73.8 to 93.0%) | 94.0% (83.8 to 97.9%) |
| cardboard (50) | 62.0% (48.2 to 74.1%) | 74.0% (60.4 to 84.1%) | 92.0% (81.2 to 96.8%) | 96.0% (86.5 to 98.9%) |
| food scraps (166) | 94.6% (90.0 to 97.1%) | 97.6% (94.0 to 99.1%) | 97.0% (93.1 to 98.7%) | 94.6% (90.0 to 97.1%) |
| tissue (34) | 50.0% (34.1 to 65.9%) | 55.9% (39.5 to 71.1%) | 73.5% (56.9 to 85.4%) | 91.2% (77.0 to 97.0%) |
| chip bag (172) | 97.7% (94.2 to 99.1%) | 98.3% (95.0 to 99.4%) | 98.8% (95.9 to 99.7%) | 99.4% (96.8 to 99.9%) |
| foam cup (28) | 75.0% (56.6 to 87.3%) | 78.6% (60.5 to 89.8%) | 96.4% (82.3 to 99.4%) | 96.4% (82.3 to 99.4%) |
| battery (100) | 75.0% (65.7 to 82.5%) | 87.0% (79.0 to 92.2%) | 98.0% (93.0 to 99.4%) | 100.0% (96.3 to 100.0%) |
| light bulb (100) | 86.0% (77.9 to 91.5%) | 95.0% (88.8 to 97.8%) | 98.0% (93.0 to 99.4%) | 100.0% (96.3 to 100.0%) |

## What this does NOT prove

- **It does not prove 99% is the best cutoff.** It was picked using these same photos.
- **It does not show how this works in my real bin.** These are web photos.
- **v2's score may be a bit high.** I chose its training data after seeing v1's mistakes on these 800 photos.
- **Claude's score may be a bit high.** It may have seen some of these public photos before.

## Files

- `predictions_99.csv`: every photo with all four answers
- `summary_99.csv`: every score and test
- `sure_but_wrong_99.csv`: the 20 photos listed above
