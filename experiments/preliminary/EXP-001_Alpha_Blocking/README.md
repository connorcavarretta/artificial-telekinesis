# EXP-001 Alpha blocking

## Background

During relaxed wakefulness, alpha oscillations (8–13 Hz) often become more prominent over the back of the scalp when the eyes close. The reduction when the eyes open is called alpha blocking. This experiment examines that pattern in one participant using two separate baseline runs.

## Objectives

- Verify the integrity and comparability of S001's baseline recordings.
- Plot raw O1, Oz and O2 traces and compare their power spectral densities.
- Quantify absolute and percentage changes in alpha power and map the change across the scalp.

## Hypothesis

Mean integrated 8–13 Hz power across O1, Oz and O2 will be higher during eyes closed (R02) than eyes open (R01).

## Run Phases 1–4

From the repository root with the project environment active, run

```powershell
python experiments/preliminary/EXP-001_Alpha_Blocking/src/run_experiment.py
```

The runner reads [experiment.json](config/experiment.json), the two EDF files in `eegdata/S001/` and `eegdata/SHA256SUMS.txt`. It verifies hashes, checks samples and channel labels, and records metadata, annotations and raw voltage ranges in [inspection.json](results/inspection.json). It leaves the EDFs unchanged. Reserve `data/` for processed signals and `results/figures/` for plots.

## Evaluation plan

After visual inspection, estimate Welch spectra using four-second windows with 50% overlap. Integrate each electrode's spectrum from 8 to 13 Hz, then average the three powers per run. Report closed minus open and the percentage change relative to open. Inspect individual channels and scalp maps for consistency. One run per condition limits conclusions to this comparison.

## Status

The command generates [nine figures](results/figures/) excluding the verified zero padding. The six time-domain figures each use a common voltage scale. The middle five seconds and middle second use matched elapsed times. The two-second peak windows center on each trace's largest absolute sample independently.

Phase 3 checks the T0 duration and filters each continuous run separately at the original reference. SciPy 1.18.1 applies a Butterworth bandpass (order parameter 4, 1–40 Hz design edges) in second-order sections forward and backward with three seconds of odd extension at each end. This offline procedure has zero phase and squares the single-pass magnitude response. Interpret edges cautiously.

Regenerate local data/S001R01.npz and data/S001R02.npz with the command above. Each contains eeg_uV (channels × samples), channels, sampling_hz, sos coefficients, scipy version and a possible_artifact Boolean mask (one value per sample). Flags are advisory, with start inclusive and end exclusive. No samples inside T0 were removed. [Filter QC](results/filter_qc.csv) compares population standard deviation and peak-to-peak voltage across full baselines.

## Phase 4 spectral comparisons

Welch estimates average one-sided, mean-detrended periodic Hann periodograms in linear units. At 160 Hz each 4 s window contains 640 samples, with a 320-sample hop and 0.25 Hz bin spacing. The last 0.2 s cannot complete another window. Screening drops whole windows touching flagged samples without joining segments.

[PSD data](results/psd.csv) cover 0–80 Hz. Mean is the arithmetic average of O1, Oz and O2 spectral densities. [Peak bins](results/psd_peaks.csv) report the largest density within 8–13 Hz, even when no clear peak exists. Figures show 0–45 Hz on a log scale and 6–15 Hz on a shared linear scale.

See [observations](docs/observations.md) and [conclusions](docs/conclusions.md). Alpha-band integration is pending.
