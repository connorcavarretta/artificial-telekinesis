# EXP-002: Motor Execution ERD

**Status** — Analysis complete for S001. [Read the 12-page report](docs/EXP-002_Motor_Execution_ERD.pdf) or [review the conclusions](docs/conclusions.md).

The planned mean central percentage change was −9.37% for left mu, +11.90% for right mu, +2.54% for left beta and −3.76% for right beta. Left mu favored C4 in all three runs. Right mu did not consistently favor C3. These data do not establish reliable directional control.

## Results

- [Resting baseline](docs/baseline.md) and [time-frequency review](docs/time_frequency.md)
- [Trial distributions](results/figures/11_trials.png), [scalp maps](results/figures/12_scalp.png) and [influential pairs](results/figures/13_influence.png)
- [Trial power by site](results/trial_power.csv), [central and regional trial estimates](results/trial_erd.csv) and [run means by channel](results/site_means.csv)
- [Screening ledger](results/screening.csv) and [primary and sensitivity results](results/summary.csv). The strict scalp screen leaves no R03 left trials. Undefined three-run estimates appear as nan.

## Review the epochs

Start with the [observations and six figures](docs/observations.md). The [epoch ledger](results/epochs.csv) lists zero-based sample bounds with exclusive stops. On T0 rows, hand identifies the upcoming cue. The [inspection record](results/inspection.json) includes checksums, software versions and reconstruction checks.

Run from the repository root with the project environment active.

```powershell
python experiments/preliminary/EXP-002_Motor_Execution_ERD/src/run_experiment.py
python experiments/preliminary/EXP-002_Motor_Execution_ERD/src/baseline.py
python experiments/preliminary/EXP-002_Motor_Execution_ERD/src/time_frequency.py
python experiments/preliminary/EXP-002_Motor_Execution_ERD/src/erd.py
python experiments/preliminary/EXP-002_Motor_Execution_ERD/src/report.py
```

The [configuration](config/experiment.json) pins the three EDF inputs. Each [data](data/) archive stores unfiltered rest_uV (15 × 64 × 672) and movement_uV (15 × 64 × 656) in pair, channel, sample order at 160 Hz. Array index 0 corresponds to pair 1. Channels are uppercase. The archives also contain movement labels and run-relative rest, cue and stop sample indices. No baseline subtraction, filtering, rereferencing or rejection has been applied.

## What we want to learn

[EXP-001](../EXP-001_Alpha_Blocking/docs/conclusions.md) found a strong posterior alpha difference between eyes-open and eyes-closed recordings in S001. [EXP-008](../../trials/EXP-008_Embedded_Control_Alpha_Blocking/README.md) explored how an embedded device could use that signal to control an LED. A useful next question is whether a person could select between two commands by engaging different hands.

This experiment asks two questions in order.

1. **Can we see movement?** Does central EEG power fall during repeated fist movements compared with nearby rest?
2. **Can we tell which hand moved?** Does the larger drop switch sides when the participant switches hands?

The distinction matters. A symmetric drop could motivate a movement detector while offering little evidence for left and right commands. A repeatable side difference would justify testing a simple C3–C4 feature on unseen runs and, later, during imagined movement. Physical execution gives us a reference for those studies. It includes muscle activity and sensory feedback, so success here cannot establish movement-free control.

## Background and hypothesis

Event-related desynchronization (ERD) describes a decrease in rhythmic power relative to a reference interval. Here we will measure **mu (8–13 Hz)** and **beta (13–30 Hz)** separately. Mu overlaps the posterior alpha frequencies studied in EXP-001. A decrease around 10 Hz is more persuasive evidence for a sensorimotor response if it concentrates over central electrodes and changes sides with the hand.

We expect both bands to lose power during movement, with the larger decrease over the hemisphere opposite the moving hand. [Derambure et al.](https://pubmed.ncbi.nlm.nih.gov/10093818/) observed that an initially contralateral response could spread to both sides during execution. We will therefore inspect the time course alongside the sustained average.

| Movement | Contralateral | Ipsilateral | Predicted larger drop |
|---|---|---|---|
| Left fist (T1) | C4 | C3 | C4 |
| Right fist (T2) | C3 | C4 | C3 |

Cz is a midline comparison. It contributes to the central average and stays out of the side contrast.

## Recordings and feasibility

Use the shared files at `eegdata/S001/S001R{03,07,11}.edf` from [PhysioNet EEGMMIDB v1.0.0](https://physionet.org/content/eegmmidb/1.0.0/). These are executed left/right fist runs. Apply this label mapping only to these runs. See the repository [recording guide](../../../docs/dataset.md).

| Run | T0 rest | T1 left | T2 right |
|---|---:|---:|---:|
| R03 | 15 | 8 | 7 |
| R07 | 15 | 8 | 7 |
| R11 | 15 | 7 | 8 |
| **Total** | **45** | **23** | **22** |

The local EDF annotations show a 4.2 s T0 immediately before every 4.1 s movement cue. All three headers contain C3, Cz and C4 with trailing dots. These counts describe available pairs before quality checks. Time zero is cue onset. Actual muscle onset and compliance are unknown.

## Analysis plan

1. **Build a trial ledger.** Read the continuous EDFs with MNE, verify sampling rate and units, normalize channel names and preserve the recorded reference for the primary analysis. Match every movement to its preceding T0 within the run. Save run, trial, hand, previous hand, sample bounds and quality flags. Verify counts against the table and inspect example traces before averaging.

2. **Pair equal windows.** Retain the full rest and movement epochs for time courses. Compare **−3 to −1 s** of rest with **+1 to +3 s** of movement, excluding right endpoints. This leaves room for recovery from the previous movement and avoids the immediate cue transition. Check sensitivity to using −2.5 to −0.5 s as baseline. Inspect rest power by previous hand for lingering beta rebound.

3. **Measure power.** Use detrended 1 s Hann windows stepped by 0.1 s across each pair. Average linear power spectra from windows wholly inside each comparison interval. Integrate 1 Hz bins from 8 through 12 for mu and 13 through 30 for beta, in µV². Plot 4–40 Hz power change relative to each trial’s mean rest spectrum at each frequency for both hands at C3, Cz and C4. Mark the cue and analysis windows. Each plotted time represents a full second of data.

4. **Quantify ERD.** For each trial, channel and band compute `100 × (movement power − rest power) / rest power`. A fall from 10 to 7 µV² gives **−30%**. Flag invalid or nonpositive baselines and omit undefined ratios. Keep both absolute powers so small denominators can be reviewed.

5. **Test the predictions separately.** For each band, average C3, Cz and C4 ERD per trial for the movement estimate. Compute `ipsilateral ERD − contralateral ERD` per trial for the hand estimate. A positive difference in percentage points favors the prediction. Show individual trials, hand means within each run and equally weighted run means per hand. Report each hand separately so a fixed one-sided effect cannot masquerade as a reversal. Examine overlap in the unflipped C3 minus C4 distributions. Overlapping spectral windows are never independent trials.

6. **Check spatial specificity and artifacts.** Map mean ERD by hand and band across all available scalp channels on a shared scale. Compare central responses with O1/Oz/O2, frontal and temporal sites. Inspect raw traces for blinks, abrupt shifts, clipping and flat channels. Flag unusually large peak-to-peak amplitudes and 35–55 Hz power in either window using the within-run channel median plus three scaled median absolute deviations. Review zero-spread cases manually. Compare flags by hand and rerun summaries excluding flagged pairs, reporting counts and changes. Broadband increases can suggest muscle contamination. EEG alone cannot rule it out.

## How to interpret the outcome

| Observed pattern | Next project decision |
|---|---|
| Central ERD and predicted side reversal recur across runs and survive screening | Test the signed C3 minus C4 feature with whole runs held out, then compare with motor imagery. |
| Central ERD is consistent but side differences overlap or reverse unpredictably | Explore movement versus rest first. Inspect early versus sustained responses before proposing directional control. |
| Changes are mostly posterior, track artifacts or depend on baseline choice | Investigate cue effects, recovery and contamination before selecting a control feature. |
| Neither band shows a stable decrease | Document the null or inconclusive result and check replication in other subjects. |

Judge mu and beta separately. Report disagreements across runs and hands. This single-subject study estimates effect size and consistency. It does not measure decoder accuracy, latency or population generalization.

## Completion checklist

- [x] Extract paired rest and movement epochs and reconcile retained counts.
- [x] Generate time-frequency plots for both hands and all three central sites.
- [x] Report absolute powers and signed mu and beta ERD by run and hand.
- [x] Compare contralateral and ipsilateral responses and produce scalp maps.
- [x] Document artifact review, exclusions and baseline sensitivity.
- [x] Record findings, limitations and the recommended next experiment.

The report narrative is specific to the reviewed S001 results. Reassess it before using changed inputs or parameters.
