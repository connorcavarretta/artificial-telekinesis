# EXP-001 observation log

## Phase 1 inspection

Source: EEGMMIDB 1.0.0 per repository README, S001, working tree based on 171b73c. [Inspection output](../results/inspection.json) records file hashes, software versions and configuration.

Both files match the repository SHA-256 manifest. They share 64 channels in identical order, sampled at 160 Hz. All values are finite. No channel is constant over the full file.

Each file contains 9,760 samples per channel (61 s). The single T0 annotation spans 0–60.2 s. All 64 channels are zero for the remaining 128 samples. Run IDs distinguish the eye conditions because both annotations use T0.

| Raw range (µV) | R01 open | R02 closed |
|---|---:|---:|
| O1 | −239 to 262 | −334 to 294 |
| Oz | −213 to 264 | −309 to 257 |
| O2 | −216 to 227 | −302 to 276 |

The ranges cover all frequencies. MNE found no embedded montage. All normalized labels match the colin27_1005 template. The acquisition reference remains unverified.

## Phase 2 raw traces

- [Full baseline](../results/figures/01_baseline.png) shows broader voltage swings throughout much of R02. R01 includes a prominent upward shift around 37–38 s at O1 and Oz.
- [27.6–32.6 s](../results/figures/02_five_seconds.png) shows recurring waves in R02 with changing amplitude. They weaken near 30 s and strengthen again around 31 s.
- [29.6–30.6 s](../results/figures/03_one_second.png) shows several R02 cycles spaced roughly one 0.1 s grid interval apart. This visual estimate motivates spectral testing.
- [Independent peak windows](../results/figures/04_extremes.png) show coincident R02 minima at O1 and Oz near 25.99 s. O2 reaches its largest magnitude later at 43.77 s. R01 O2 also shows a short rhythmic burst near 25 s.

## Phase 3 preprocessing

[Regional review](../results/figures/05_regional_review.png) compares eight electrodes on a shared scale. R01 shows large Fpz swings at 24-26 s and two frontal peaks at 37-39 s. These may involve eye movements. The posterior burst near 25 s overlaps frontal activity. R02 shows repeating posterior waves around both extremes without comparable frontal excursions.

[Filter comparison](../results/figures/06_filter_comparison.png) shows attenuation of the slow R01 shift at 37-39 s. The R01 burst and both R02 rhythms remain visible. Across O1, Oz and O2, full-run voltage SD after filtering ranges from 39.16 to 40.03 microvolts open and 66.71 to 73.33 closed.

Both saved arrays contain 64 x 9632 finite values. For unit sinusoids sampled at 160 Hz over 60.2 s, excluding five seconds per edge, filtered/input SD ratios were 0.0000022 at 0.2 Hz, 1.000000 at 10 Hz and 0.000759 at 60 Hz.

## Phase 4 Welch spectra

- [Raw](../results/figures/07_psd_raw.png) shows a narrow R02 peak at 10 Hz across all three electrodes. At that frequency the mean PSD is 2588.91 versus 34.73 microvolts squared per Hz in R01.
- [Filtered](../results/figures/08_psd_filtered.png) retains the same 10 Hz values to two decimals. At 1 Hz R01 falls from 543.21 to 155.46 and R02 from 609.72 to 165.66. Both runs use 29 windows.
- [Screened](../results/figures/09_psd_screened.png) omits R01 windows starting at 22, 24, 34, 36 and 38 s, leaving 24. R01 mean density at 10 Hz falls to 33.25, while its largest in-band bin at 8.25 Hz rises from 76.78 to 84.68. R02 retains all 29 windows by design.

Filtered and screened estimates agreed with scipy.signal.welch for every frequency bin and electrode, using separate retained segments for the screened check.

## Phase 5 integrated alpha power

Filtered 8-13 Hz mean power was 238.12 microvolts squared open and 3287.05 closed. All three electrodes showed higher power with eyes closed. Relative to 1-40 Hz power, alpha accounted for 15.68% open and 66.80% closed. Raw and filtered ratios both rounded to 13.80. Screening five R01 windows reduced open power to 210.18 and increased the ratio to 15.64.

A manual weighted sum of saved PSD bins reproduced all 12 table rows. Welch integration of a 10 Hz sinusoid with 10 microvolts peak amplitude returned the expected 50 microvolts squared.

## Phase 6 temporal stability

The original grids yield 239, 119, 59 and 29 windows per run. Closed absolute power exceeds open in 97.62%, 99.01%, 99.22% and 100% of cross-run pairs respectively. Relative power gives 96.45%, 98.81%, 99.77% and 100%. The two-second absolute count of reversed or tied pairs falls from 27/3481 to 1/3127 after screening. The 24-26 s R01 window reaches 3014.70 microvolts squared.

On the four-second grid, open maximum and closed minimum are 571.46 and 1608.43 microvolts squared. Shifting starts by one second gives 1619.57 and 1198.49 respectively. Relative power stays separated on both grids (shifted open maximum 36.95%, closed minimum 44.82%).

Direct FFT calculations reproduced all 892 primary window measurements and flags. Four-second mean absolute power matched Phase 5 for both runs with and without screening.

## Phase 7 spatial distribution

All 64 channels showed greater alpha power in R02. PO8 ranked first in closed power (3929.89 microvolts squared), absolute increase (3747.13) and blocking (95.35%). Blocking ranks for O1, O2 and Oz were 2, 3 and 6. P8 ranked fifth by percentage and twelfth by absolute difference. Midline blocking rose from Fz (66.0%) through Cz (75.5%) and Pz (84.7%) to Oz (92.1%).

Independent FFT calculations reproduced both runs' channel powers and relative shares. All three original electrode measurements matched Phase 5.
