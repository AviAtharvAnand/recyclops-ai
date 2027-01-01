# Real-life test: all tables

Made by `scripts/real400_score.py` from the saved answers.

## Main table: all 349 photos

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

## Items v2 knows: 167 photos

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
| Average time | 0.019 s | 1.040 s | 0.528 s | 0.247 s |
| Median time | 0.011 s | 0.924 s | 0.093 s | 0.012 s |
| Cost | $0.0000 | $0.0203 | $0.0099 | $0.0045 |
| Photos sent to Claude | 0 | 167 | 76 | 35 |

## Items v2 never learned: 182 photos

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
| Average time | 0.011 s | 1.156 s | 0.942 s | 0.403 s |
| Median time | 0.010 s | 1.065 s | 0.942 s | 0.013 s |
| Cost | $0.0000 | $0.0243 | $0.0198 | $0.0082 |
| Photos sent to Claude | 0 | 182 | 145 | 64 |

## Clean photos: 146 photos

|  | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|
| **Right bin** | **67.1%** (98/146) | **98.6%** (144/146) | **93.8%** (137/146) | **82.9%** (121/146) |
| 95% range | 59.1 to 74.2% | 95.1 to 99.6% | 88.7 to 96.7% | 75.9 to 88.1% |
| Recycling (9) | 88.9% | 100.0% | 100.0% | 88.9% |
| Compost (23) | 87.0% | 100.0% | 95.7% | 87.0% |
| Landfill (33) | 93.9% | 100.0% | 100.0% | 100.0% |
| Hazardous (81) | 48.1% | 97.5% | 90.1% | 74.1% |
| Average of the 4 bin scores | 79.5% | 99.4% | 96.4% | 87.5% |
| Hazardous items in a wrong bin | 42 of 81 | 2 of 81 | 8 of 81 | 21 of 81 |
| Normal items in hazardous | 1 of 65 | 0 of 65 | 0 of 65 | 1 of 65 |
| Average time | 0.022 s | 0.995 s | 0.596 s | 0.253 s |
| Median time | 0.012 s | 0.863 s | 0.631 s | 0.014 s |
| Cost | $0.0000 | $0.0173 | $0.0101 | $0.0042 |
| Photos sent to Claude | 0 | 146 | 81 | 35 |

## Not-clean photos: 203 photos

|  | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|
| **Right bin** | **64.5%** (131/203) | **86.7%** (176/203) | **84.2%** (171/203) | **78.8%** (160/203) |
| 95% range | 57.7 to 70.8% | 81.3 to 90.7% | 78.6 to 88.6% | 72.7 to 83.9% |
| Recycling (75) | 82.7% | 82.7% | 84.0% | 86.7% |
| Compost (65) | 76.9% | 90.8% | 92.3% | 89.2% |
| Landfill (50) | 26.0% | 86.0% | 74.0% | 58.0% |
| Hazardous (13) | 46.2% | 92.3% | 84.6% | 61.5% |
| Average of the 4 bin scores | 57.9% | 87.9% | 83.7% | 73.9% |
| Hazardous items in a wrong bin | 7 of 13 | 1 of 13 | 2 of 13 | 5 of 13 |
| Normal items in hazardous | 7 of 190 | 1 of 190 | 3 of 190 | 3 of 190 |
| Average time | 0.009 s | 1.176 s | 0.850 s | 0.382 s |
| Median time | 0.008 s | 1.079 s | 0.899 s | 0.011 s |
| Cost | $0.0000 | $0.0274 | $0.0196 | $0.0085 |
| Photos sent to Claude | 0 | 203 | 140 | 64 |

## Without debatable items: 259 photos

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
| Average time | 0.016 s | 1.055 s | 0.629 s | 0.292 s |
| Median time | 0.010 s | 0.927 s | 0.636 s | 0.012 s |
| Cost | $0.0000 | $0.0314 | $0.0185 | $0.0083 |
| Photos sent to Claude | 0 | 259 | 146 | 68 |

## Clean and not-clean photos inside each bin (right bin)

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

## By photo source (right bin)

| Group | Photos | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|---|
| RealWaste | 51 | 82.4% | 92.2% | 96.1% | 92.2% |
| TACO | 126 | 57.9% | 83.3% | 79.4% | 74.6% |
| Web (Open Food Facts) | 29 | 96.6% | 100.0% | 100.0% | 100.0% |
| Web (Wikimedia Commons) | 143 | 60.1% | 97.2% | 90.9% | 77.6% |

## By photo source, split by known and new items (right bin)

| Group | Photos | A: v2 | B: Claude | C: hybrid 99% | C: hybrid 80% |
|---|---|---|---|---|---|
| RealWaste, knows | 24 | 83.3% | 87.5% | 95.8% | 87.5% |
| RealWaste, new | 27 | 81.5% | 96.3% | 96.3% | 96.3% |
| TACO, knows | 44 | 81.8% | 77.3% | 79.5% | 84.1% |
| TACO, new | 82 | 45.1% | 86.6% | 79.3% | 69.5% |
| Web (Open Food Facts), knows | 29 | 96.6% | 100.0% | 100.0% | 100.0% |
| Web (Wikimedia Commons), knows | 70 | 65.7% | 97.1% | 90.0% | 82.9% |
| Web (Wikimedia Commons), new | 73 | 54.8% | 97.3% | 91.8% | 72.6% |

## True bin and chosen bin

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

## McNemar tests

| Pair | Only the first was right | Only the second was right | Change in points | 95% range | p |
|---|---|---|---|---|---|
| A: v2 vs B: Claude | 12 | 103 | +26.1 | +20.6 to +31.5 | 3.4e-19 |
| A: v2 vs C: hybrid 99% | 9 | 88 | +22.6 | +17.5 to +27.8 | 2e-17 |
| B: Claude vs C: hybrid 99% | 15 | 3 | -3.4 | -5.7 to -1.1 | 0.0075 |

## What the hybrid did

| Method | Sent to Claude | Fixed by Claude | Made worse by Claude | Kept from v2 | Kept but wrong |
|---|---|---|---|---|---|
| C: hybrid 99% | 221 | 88 | 9 | 128 | 17 |
| C: hybrid 80% | 99 | 52 | 0 | 250 | 60 |

## Wrong answers for each kind of item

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
| phones | hazardous | new | 10 | 6 | 0 | 0 | 3 |
| bulbs incandescent | hazardous | knows | 6 | 3 | 1 | 1 | 1 |
| foam cups | landfill | knows | 4 | 3 | 1 | 1 | 2 |
| fruit veg peels | compost | knows | 14 | 3 | 1 | 1 | 2 |
| chargers cables | hazardous | new | 8 | 4 | 0 | 0 | 1 |
| chemical bottles | hazardous | new | 6 | 3 | 0 | 1 | 1 |
| newspaper magazines mail | recycling | knows | 6 | 1 | 2 | 1 | 1 |
| small electronics | hazardous | new | 8 | 4 | 0 | 0 | 1 |
| tea bags | compost | new | 9 | 2 | 1 | 1 | 2 |
| twigs | compost | new | 6 | 2 | 1 | 1 | 1 |
| batteries lithium | hazardous | knows | 8 | 2 | 0 | 1 | 1 |
| cardboard boxes | recycling | knows | 6 | 1 | 1 | 1 | 1 |
| coffee filters | compost | new | 6 | 2 | 0 | 1 | 2 |
| glass bottles | recycling | new | 19 | 3 | 0 | 0 | 1 |
| jugs detergent shampoo | recycling | knows | 8 | 1 | 1 | 1 | 1 |
| bulbs led | hazardous | knows | 6 | 2 | 0 | 0 | 1 |
| candy other wrappers | landfill | new | 7 | 2 | 0 | 0 | 1 |
| dead leaves | compost | new | 10 | 2 | 0 | 0 | 0 |
| leftovers | compost | knows | 8 | 2 | 0 | 0 | 1 |
| plastic drink bottles | recycling | knows | 12 | 0 | 1 | 1 | 0 |
| bulbs cfl tube | hazardous | knows | 6 | 1 | 0 | 0 | 0 |
| chip bags | landfill | knows | 20 | 1 | 0 | 0 | 0 |
| grass clippings | compost | new | 6 | 1 | 0 | 0 | 0 |
| wilted flowers | compost | new | 10 | 1 | 0 | 0 | 0 |
| coffee grounds | compost | knows | 6 | 0 | 0 | 0 | 0 |
| eggshells | compost | knows | 7 | 0 | 0 | 0 | 0 |
| glass jars | recycling | new | 5 | 0 | 0 | 0 | 0 |
| other snack bags | landfill | knows | 12 | 0 | 0 | 0 | 0 |
| steel food cans | recycling | knows | 4 | 0 | 0 | 0 | 0 |

## Claude's answers

Status: {'ok': 349}, retries: 0
