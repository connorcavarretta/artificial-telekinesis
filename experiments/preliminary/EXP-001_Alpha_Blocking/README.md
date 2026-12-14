# EXP-001 Alpha blocking

## Background

During relaxed wakefulness, alpha oscillations (8–13 Hz) often become more prominent over the back of the scalp when the eyes close. The reduction when the eyes open is called alpha blocking. This experiment examines that pattern in one participant using two separate baseline runs.

## Objectives

- Verify the integrity and comparability of S001's baseline recordings.
- Plot raw O1, Oz and O2 traces and compare their power spectral densities.
- Quantify absolute and percentage changes in alpha power and map the change across the scalp.

## Hypothesis

Mean integrated 8–13 Hz power across O1, Oz and O2 will be higher during eyes closed (R02) than eyes open (R01).

## Run Phases 1 and 2

From the repository root with the project environment active, run

```powershell
python experiments/preliminary/EXP-001_Alpha_Blocking/src/run_experiment.py
```

The runner reads [experiment.json](config/experiment.json), the two EDF files in `eegdata/S001/` and `eegdata/SHA256SUMS.txt`. It verifies hashes, checks samples and channel labels, and records metadata, annotations and raw voltage ranges in [inspection.json](results/inspection.json). It leaves the EDFs unchanged. Reserve `data/` for processed signals and `results/figures/` for plots.

## Evaluation plan

After visual inspection, estimate Welch spectra using four-second windows with 50% overlap. Integrate each electrode's spectrum from 8 to 13 Hz, then average the three powers per run. Report closed minus open and the percentage change relative to open. Inspect individual channels and scalp maps for consistency. One run per condition limits conclusions to this comparison.

## Status

Phases 1 and 2 complete. The same command generates [four raw trace comparisons](results/figures/) excluding the verified zero padding. Each figure uses one voltage scale across all panels. The middle five seconds and middle second use matched elapsed times. The two-second peak windows center on each trace's largest absolute sample independently.

See [observations](docs/observations.md) and [conclusions](docs/conclusions.md). Preprocessing and spectral analysis are pending.
