# My model vs Claude: which sorts trash photos better?

**Claude won.** It picked the right bin for 97.8% of 800 photos. The hybrid got 91.8%, and my v2 model got 86.9%.

The hybrid was clearly better than v2 alone, but not as good as Claude alone.

![Right bin for each method](chart1_right_bin.png)

## What I compared

- **A: my v2 model.** It runs on my own computer.
- **B: Claude Haiku 5.5.** Each photo is sent over the internet to Anthropic.
- **C: hybrid.** It uses v2 when v2 is at least 80% sure, and asks Claude otherwise.
- **A with my landfill rule.** This is my current rule: anything v2 is under 80% sure about goes to landfill.

All of them were scored on the same 800 photos. Claude saw only the photo and the same prompt every time. It never saw file names, labels or v2's answers.

## Results

| | A: v2 | A + landfill rule | B: Claude | C: hybrid |
|---|---|---|---|---|
| **Right bin** | 86.9% | 81.8% | **97.8%** | 91.8% |
| 95% range | 84.4 to 89.0% | 78.9 to 84.3% | 96.5 to 98.6% | 89.6 to 93.5% |
| **Right item** | 85.2% | does not apply | **97.6%** | 90.9% |
| 95% range | 82.6 to 87.5% | does not apply | 96.3 to 98.5% | 88.7 to 92.7% |
| Batteries and bulbs in a wrong bin (of 200) | 37 | 48 | **0** | 17 |
| ...of those, in landfill | 1 | 31 | **0** | **0** |
| Normal items put in hazardous (of 600) | 11 | 5 | **0** | 5 |
| Median time per photo | **0.006 s** | same as A | 0.68 s | 0.006 s |
| Slowest photo | **0.015 s** | same as A | 2.74 s | 1.99 s |
| API cost for 800 photos | **$0** | **$0** | $0.097 | $0.012 |

A "95% range" shows how much a score could move just from the luck of which photos were picked.

Claude gave no invalid answers and no refusals.

## Could the difference just be luck?

Very unlikely. The McNemar test looks only at photos where one method was right and the other was wrong.

| Right bin | Only the first was right | Only the second was right | Difference (95% range) | p-value |
|---|---|---|---|---|
| A vs B | 13 photos | 100 photos | B is 10.9 points better (8.5 to 13.4) | less than 0.001 |
| A vs C | 3 photos | 42 photos | C is 4.9 points better (3.4 to 6.5) | less than 0.001 |

A p-value under 0.05 is usually called "statistically significant". These are far below that.

## Did the hybrid help?

Yes. v2 was unsure about 96 of the 800 photos, so those went to Claude:

- **42 fixed:** v2 had the wrong bin and Claude had the right one.
- **3 made worse:** v2 had the right bin and Claude had the wrong one.
- **51 no change:** 48 were right both ways and 3 were wrong both ways.

**Its weak spot is that v2 can be sure and still wrong.** v2 was at least 80% sure on the other 704 photos, but 60 of those were in the wrong bin. The hybrid never asks Claude about them. They include 17 batteries and bulbs, which is why the hybrid still makes hazardous mistakes.

## My landfill rule made things worse

Sending unsure photos to landfill lowered the score from 86.9% to 81.8%. It also raised the batteries and bulbs in landfill from 1 to 31. It did one thing better: fewer normal items went into hazardous (5 instead of 11).

## Results for each item

![Right bin for each item](chart2_by_item.png)

| Right bin | Photos | A: v2 | B: Claude | C: hybrid |
|---|---|---|---|---|
| Plastic bottle | 50 | 96.0% | 100.0% | 100.0% |
| Aluminum can | 50 | 98.0% | 100.0% | 100.0% |
| Paper | 50 | 62.0% | 94.0% | 74.0% |
| Cardboard | 50 | 78.0% | 98.0% | 84.0% |
| Food scraps | 166 | 95.2% | 94.6% | 97.6% |
| Tissue | 34 | 50.0% | 91.2% | 55.9% |
| Chip bag | 172 | 97.7% | 99.4% | 98.3% |
| Foam cup | 28 | 78.6% | 96.4% | 78.6% |
| Battery | 100 | 76.0% | 100.0% | 88.0% |
| Light bulb | 100 | 87.0% | 100.0% | 95.0% |

v2's weakest items were tissue and paper. On food scraps, v2 and Claude were about equal. Items with few photos, like foam cups and tissues, are less certain. `summary.csv` has the right-item scores and the 95% ranges.

## Exploratory only: other cutoffs

The main result uses the 80% cutoff I chose before the test. **These other cutoffs are exploratory.** Choosing the best one from the same photos would be unfair, so a new cutoff needs testing on new photos.

| Cutoff | Photos sent to Claude | Right bin |
|---|---|---|
| 50% | 18 | 88.1% |
| 60% | 44 | 89.9% |
| 70% | 66 | 90.6% |
| 75% | 81 | 90.9% |
| **80% (main result)** | **96** | **91.8%** |
| 85% | 111 | 92.8% |
| 90% | 136 | 93.4% |
| 95% | 171 | 94.6% |
| 99% | 275 | 96.4% |

## What this test does NOT prove

- **It does not show how well these work in my real bin.** These are web photos. My bin's camera, lighting and trash could give different scores for all three.
- **The 800 photos were not completely new to v2's design.** I chose v2's training data after seeing v1's mistakes on these same photos, so v2's score may be higher than it would be on new ones.
- **Claude may have seen some of these photos before.** They are public, so some could have been in its training data. That could make its score too high, and I can't check.
- **It does not test an empty bin.** "Empty" was a choice, but none of the photos were empty.
- **"Zero mistakes" does not mean "never makes mistakes".** With 0 wrong out of 200 batteries and bulbs, Claude's true error rate could still be as high as about 2%.
- **The mix of items may not match real trash.** Chip bags and food scraps make up 42% of the photos.
- **Some labels are hard to judge.** A few of the photos Claude got "wrong" are unclear even to a person. I did not change any labels.
- **The speeds are only for my PC and internet connection.** v2 would run at a different speed on a small computer. Claude also needs internet, and v2 does not.

## Files

- `predictions.csv`: every photo with all the answers
- `summary.csv`: every score
- `prompt.txt`: the exact prompt and settings
- `claude_answers.jsonl`: Claude's saved answers, times and costs
- `v2_times.csv`: v2's time for each photo
