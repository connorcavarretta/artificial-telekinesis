# Phase 1 observations

Source: EEGMMIDB 1.0.0 per repository README, S001, working tree based on 171b73c. [Inspection output](../results/inspection.json) records file hashes, software versions and configuration.

Both files match the repository SHA-256 manifest. They share 64 channels in identical order, sampled at 160 Hz. All values are finite. No channel is constant over the full file.

Each file contains 9,760 samples per channel (61 s). The single T0 annotation spans 0–60.2 s. All 64 channels are zero for the remaining 128 samples. Run IDs distinguish the eye conditions because both annotations use T0.

| Raw range (µV) | R01 open | R02 closed |
|---|---:|---:|
| O1 | −239 to 262 | −334 to 294 |
| Oz | −213 to 264 | −309 to 257 |
| O2 | −216 to 227 | −302 to 276 |

Inspect these excursions in the time plots before choosing artifact exclusions. The ranges cover all frequencies.

MNE found no embedded montage. All normalized labels match the colin27_1005 template. Future maps should identify positions as estimates. The acquisition reference remains unverified. No re-referencing or filtering was applied.

## Phase 2 raw traces

- [Full baseline](../results/figures/01_baseline.png) shows broader voltage swings throughout much of R02. R01 includes a prominent upward shift around 37–38 s at O1 and Oz.
- [27.6–32.6 s](../results/figures/02_five_seconds.png) shows recurring waves in R02 with changing amplitude. They weaken near 30 s and strengthen again around 31 s.
- [29.6–30.6 s](../results/figures/03_one_second.png) shows several R02 cycles spaced roughly one 0.1 s grid interval apart. This visual estimate motivates spectral testing.
- [Independent peak windows](../results/figures/04_extremes.png) show coincident R02 minima at O1 and Oz near 25.99 s. O2 reaches its largest magnitude later at 43.77 s. R01 O2 also shows a short rhythmic burst near 25 s.
