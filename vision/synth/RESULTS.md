# Colour detector on the synthetic dataset

800 test images, 1212 visible dummies (>= 60 px), 127 images with none. Calibrated on 36 dummies from a separate set (blue 6, green 6, magenta 6, orange 6, red 6, yellow 6); the background-tuned version also saw the non-dummy pixels of those calibration images (one empty-arena frame at the venue does the same).

These are rendered scenes, not photographs. Read the numbers as a comparison between conditions and methods, not as the accuracy to expect in the arena. Dummy colours were drawn from a wide range on purpose (saturation 0.55-1, brightness 0.45-1), so some dummies are as dull as brick.

## Summary

| | Ours, background-tuned | Ours, dummy pixels only | HSV inRange |
|---|---|---|---|
| Dummies found (recall) | 64% (770/1212) | 79% (955/1212) | 60% (733/1212) |
| Detections that are dummies (precision) | 43% | 27% | 33% |
| False alarms per image | 1.26 | 3.29 | 1.89 |
| Duplicate boxes on one dummy | 70 | 106 | 21 |
| Detection time per frame (this Mac) | 2.7 ms | 2.7 ms | 1.8 ms |

## Recall by condition

| Condition | Ours, background-tuned | Ours, dummy pixels only | HSV inRange |
|---|---|---|---|
| dist 0.45-1 m | 75% (176/236) | 83% (197/236) | 71% (168/236) |
| dist 1-2 m | 71% (309/434) | 85% (368/434) | 66% (288/434) |
| dist 2-3 m | 53% (204/388) | 72% (281/388) | 52% (202/388) |
| dist 3-3.5 m | 53% (81/154) | 71% (109/154) | 49% (75/154) |
| vis 25-50% | 54% (58/107) | 72% (77/107) | 47% (50/107) |
| vis 50-75% | 59% (114/194) | 78% (151/194) | 58% (112/194) |
| vis 75-100% | 68% (593/867) | 83% (718/867) | 65% (563/867) |
| vis <25% visible | 11% (5/44) | 20% (9/44) | 18% (8/44) |
| light bright | 67% (265/398) | 82% (327/398) | 65% (257/398) |
| light dim (ambient<0.25) | 57% (230/405) | 75% (303/405) | 53% (215/405) |
| light medium | 67% (275/409) | 79% (325/409) | 64% (261/409) |
| colour blue | 68% (158/234) | 79% (186/234) | 79% (184/234) |
| colour green | 67% (124/184) | 80% (147/184) | 52% (95/184) |
| colour magenta | 72% (118/165) | 86% (142/165) | 47% (78/165) |
| colour orange | 59% (128/216) | 69% (148/216) | 73% (157/216) |
| colour red | 59% (123/209) | 80% (167/209) | 49% (103/209) |
| colour yellow | 58% (119/204) | 81% (165/204) | 57% (116/204) |
| type box | 73% (161/220) | 88% (193/220) | 69% (152/220) |
| type cone | 76% (140/184) | 89% (163/184) | 66% (121/184) |
| type cylinder | 77% (158/205) | 88% (180/205) | 72% (148/205) |
| type lying | 49% (89/183) | 72% (131/183) | 55% (101/183) |
| type sitting | 70% (147/211) | 85% (179/211) | 63% (132/211) |
| type tag_vest | 36% (75/209) | 52% (109/209) | 38% (79/209) |

## False alarms by source

| Source | Ours, background-tuned | Ours, dummy pixels only | HSV inRange |
|---|---|---|---|
| decoy (bag) | 33 | 50 | 25 |
| decoy (bucket) | 51 | 69 | 47 |
| decoy (tarp) | 35 | 49 | 32 |
| pod (orange pod) | 344 | 340 | 349 |
| rubble / floor / wall | 546 | 2124 | 1060 |

## Colour mix-ups (Ours, background-tuned)

red reported as orange: 27, yellow reported as orange: 14.

## Range estimate (Ours, background-tuned)

Median error -2%, middle 80% between -26% and +61%. Camera height and tilt vary per image (0.26-0.30 m, 9-15 deg) while the detector assumes 0.28 m and 12 deg, so this includes the error from not measuring the mast. Dummies standing on rubble also read too far.

## Calibrated gates (background-tuned)

| Colour | Hue | Window | Min saturation |
|---|---|---|---|
| blue | -76 | ±18 | 0.40 |
| green | 143 | ±10 | 0.45 |
| magenta | -28 | ±12 | 0.55 |
| orange | 60 | ±28 | 0.38 |
| red | 30 | ±10 | 0.57 |
| yellow | 102 | ±10 | 0.35 |

Galleries of random misses and false alarms (background-tuned): `data/report/missed.jpg`, `data/report/false_alarms.jpg`.
