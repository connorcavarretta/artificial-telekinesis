# EXP-002 | S001-S109 cohort extension

[Read the 17-page report](docs/EXP-002_Cohort_109.pdf) · [Original S001 report](../docs/EXP-002_Motor_Execution_ERD.pdf)

Across 327 EDFs, 4,927 paired trials and 109 people, the main finding depends on how power is summarized. A beta reduction was more consistent than the predicted side switch. No classifier was trained.

| Analysis | People | Lower beta for both hands | Expected beta ordering for both hands | Ordering in every run for both hands |
|---|---:|---:|---:|---:|
| Original two-second windows | 107 | 71 | 32 | 3 |
| Shared 1.2-second windows | 109 | 41 | 30 | 3 |

S088 and S092 have 1.375 s rests. The original baseline would include a preceding movement or extend outside the run. Their data enter the common short analysis only. The same 107 subjects also yield 41 two-hand beta reductions with short windows. S100 has 128 Hz data with long enough rests for both analyses. These comparisons overlap.

**Scope limitation.** EXP-002 did not apply artifact removal. Only sensitivity analyses excluded flagged pairs. Eye, muscle and electrode activity may confound estimates of suppression, laterality and consistency across participants. Separate experiments evaluate artifact removal.

## Reproduction

Run these commands in order from the repository root with the project environment active. All writes by the scripts stay within this extension. Use the original local EEGMMIDB v1.0.0 EDFs in eegdata/Sxxx. The report contains reviewed narrative specific to these results.

```powershell
python -B experiments/preliminary/EXP-002_Motor_Execution_ERD/cohort/src/analyze.py
python -B experiments/preliminary/EXP-002_Motor_Execution_ERD/cohort/src/summarize.py
python -B experiments/preliminary/EXP-002_Motor_Execution_ERD/cohort/src/checks.py
python -B experiments/preliminary/EXP-002_Motor_Execution_ERD/cohort/src/figures.py
python -B experiments/preliminary/EXP-002_Motor_Execution_ERD/cohort/src/report.py
```

Python 3.12.5, MNE 1.13.2, NumPy 2.5.5, Matplotlib 3.11.2 and ReportLab. The local base revision is 63bc116. The [original manifest](results/original.sha256) covers the 39 pre-existing files, including uncommitted S001 artifacts. File hashes are byte-specific, including line endings.

## Tables and arrays

- [Recording audit](results/recordings.csv) and [pair index](results/pairs.csv) give source checksums, annotation checks, native rates, timing eligibility and zero-based cues. Full denotes original-window eligibility.
- [Runs](results/runs.csv) and [participants](results/subjects.csv) preserve each hand separately. Central is signed mean change (%) across C3, Cz and C4. Side is same minus opposite in percentage points. Rest and movement are mean powers in µV². Rates are fractions of trials averaged equally over runs. A missing run cell prevents a participant-level estimate for that hand and scenario.
- [Cohort](results/cohort.csv) includes percentiles and 95% participant bootstrap intervals for medians. [Joint counts](results/joint.csv) require both hands from the same participant. Primary and shifted use full-length intervals. Screen and strict remove pairs flagged on any central or any scalp site respectively. Short uses the common shorter windows.
- [Paired statistics](results/paired.csv) and [matched comparisons](results/comparison.csv) distinguish percentage change and log ratios. The matched sample excludes S088 and S092. The 160Hz subset also excludes S100.
- [Scalp medians](results/sites.csv) and [figures](results/figures) use a template montage. [Power archive](results/power.npz) follows pair-index order. Values have axes pair × window (primary rest, shifted rest, movement, short rest, short movement) × band (mu, beta) × site. Flags have axes pair × interval (primary rest, movement) × site. Ignore flags for full=0. Unsupported powers are NaN.
- [Patterns](results/patterns.npz) contains scalp percentages in eligible subject order × run × hand × band × channel and db in all-subject order × run × hand × central channel × frequency × center. Subject IDs ascend, runs are R03/R07/R11 and hands are left/right. The dB array has NaN for the two ineligible participants, frequencies 4-40 Hz, and centers -2.5 to +3.5 s in steps of 0.1 s.

The cross-check reproduces S001's percentage estimates and contrasts at original rounding precision, recomputes each primary and short participant effect from saved powers, and verifies the original file hashes.
