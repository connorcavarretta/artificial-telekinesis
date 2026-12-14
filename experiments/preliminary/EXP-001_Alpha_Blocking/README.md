# EXP-001 Alpha blocking

[Final experimental report (PDF)](docs/EXP-001_Alpha_Blocking.pdf) · **Analysis complete, ticket open for review.**

## Background

During relaxed wakefulness, alpha oscillations (8–13 Hz) often become more prominent over the back of the scalp when the eyes close. The reduction when the eyes open is called alpha blocking. This experiment examines that pattern in one participant using two separate baseline runs.

## Objectives

- Verify the integrity and comparability of S001's baseline recordings.
- Plot raw O1, Oz and O2 traces and compare their power spectral densities.
- Quantify absolute and percentage changes in alpha power and map the change across the scalp.

## Hypothesis

Mean integrated 8–13 Hz power across O1, Oz and O2 will be higher during eyes closed (R02) than eyes open (R01).

## Reproduce Phases 1–8

From the repository root with the project environment active and the root requirements.txt installed (including ReportLab), run

```powershell
python experiments/preliminary/EXP-001_Alpha_Blocking/src/run_experiment.py
```

The runner reads [experiment.json](config/experiment.json), the two EDF files in `eegdata/S001/` and `eegdata/SHA256SUMS.txt`. It verifies hashes, checks samples and channel labels, and records metadata, annotations and raw voltage ranges in [inspection.json](results/inspection.json). It leaves the EDFs unchanged. Reserve `data/` for processed signals and `results/figures/` for plots.

## Evaluation plan

After visual inspection, estimate Welch spectra using four-second windows with 50% overlap. Integrate each electrode's spectrum from 8 to 13 Hz, then average the three powers per run. Report closed minus open and the percentage change relative to open. Inspect individual channels and scalp maps for consistency. One run per condition limits conclusions to this comparison.

## Status

The command generates [fifteen figures](results/figures/) excluding the verified zero padding. The six time-domain figures each use a common voltage scale. The middle five seconds and middle second use matched elapsed times. The two-second peak windows center on each trace's largest absolute sample independently.

Phase 3 checks the T0 duration and filters each continuous run separately at the original reference. SciPy 1.18.1 applies a Butterworth bandpass (order parameter 4, 1–40 Hz design edges) in second-order sections forward and backward with three seconds of odd extension at each end. This offline procedure has zero phase and squares the single-pass magnitude response. Interpret edges cautiously.

Regenerate local data/S001R01.npz and data/S001R02.npz with the command above. Each contains eeg_uV (channels × samples), channels, sampling_hz, sos coefficients, scipy version and a possible_artifact Boolean mask (one value per sample). Flags are advisory, with start inclusive and end exclusive. No samples inside T0 were removed. [Filter QC](results/filter_qc.csv) compares population standard deviation and peak-to-peak voltage across full baselines.

## Phase 4 spectral comparisons

Welch estimates average one-sided, mean-detrended periodic Hann periodograms in linear units. At 160 Hz each 4 s window contains 640 samples, with a 320-sample hop and 0.25 Hz bin spacing. The last 0.2 s cannot complete another window. Screening drops whole windows touching flagged samples without joining segments.

[PSD data](results/psd.csv) cover 0–80 Hz. Mean is the arithmetic average of O1, Oz and O2 spectral densities. [Peak bins](results/psd_peaks.csv) report the largest density within 8–13 Hz, even when no clear peak exists. Figures show 0–45 Hz on a log scale and 6–15 Hz on a shared linear scale.

## Phase 5 alpha power

[Power table](results/alpha_power.csv) and [filtered comparison](results/figures/10_alpha_power.png). Integrate each linear PSD by trapezoids from 8 through 13 Hz (21 samples, 20 intervals). Average the three electrode powers before computing mean-row ratios. With O = open and C = closed, report C − O, C/O, 100(C − O)/O for increase and 100(C − O)/C for blocking. Relative alpha is 100 times alpha power divided by integrated 1–40 Hz power in the same condition and variant.

The full filtered runs are the primary comparison. Raw and screened results check sensitivity.

## Phase 6 temporal stability

Compute one mean-detrended Hann periodogram per electrode per complete filtered window with 50% overlap. Average O1, Oz and O2 spectra, then integrate as in Phase 5. Frequencies are spaced 2, 1, 0.5 and 0.25 Hz for windows of 0.5, 1, 2 and 4 seconds. Linear interpolation at missing band edges cannot recover spectral resolution. Relative percentages are averaged across windows here, unlike the ratio of averages in Phase 5.

- [Window data](results/alpha_power_windows.csv) and [time courses](results/figures/11_alpha_time.png) use each run's own clock.
- [Summary](results/temporal_summary.csv) includes population SD and coefficient of variation (100 SD / mean). Screening omits flagged windows.
- [Distributions](results/figures/12_alpha_distribution.png) and [overlap](results/temporal_overlap.csv) compare all closed/open window pairs. Positive gap means the closed minimum exceeds the open maximum. Pair counts are descriptive and dependent.
- [Alignment check](results/temporal_shifted.csv) repeats the four-second comparison starting one second later, retaining all complete windows.

## Phase 7 scalp maps

Apply the Phase 5 definitions separately to all 64 filtered channels using all 29 Welch windows per run. [Electrode rankings](results/electrode_power.csv) sort by descending percentage blocking and include ranks by closed power and absolute difference. Rank 1 is largest. These rankings are exploratory.

[Absolute power](results/figures/13_absolute.png) and [relative power](results/figures/15_relative.png) share scales within each pair. [Change maps](results/figures/14_change.png) use separate units. MNE projects colin27_1005 template locations onto a 0.11 m display sphere. Dots and selected labels mark electrodes. Colors between sensors use linear interpolation and extend to the head boundary by extrapolation. Inspect measured values in the CSV for comparisons.

## Phase 8 evaluation

S001 showed 92.76% less mean occipital alpha power with eyes open. See the [observations](docs/observations.md) for measurements and [conclusions](docs/conclusions.md) for interpretation. Page 6 of the PDF maps all six acceptance criteria to evidence.

The same command regenerates the PDF. To typeset the report again from existing results, run the experiment's src/report.py. The narrative is specific to the reviewed S001 results and must be reassessed for different inputs.
