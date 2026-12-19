# S001 resting baseline decision

Keep **−3 to −1 seconds** relative to the movement cue as the primary reference for each pair and electrode. This leaves 1.2 s after the previous cue ends and 1 s before the next cue. Use **−2.5 to −0.5 seconds** as a sensitivity check. Neither interval is demonstrably clean across all pairs. Keeping the planned primary window also avoids selecting a different denominator after seeing each trial.

## How much does half a second matter?

For each pair we averaged linear band power over C3, Cz and C4 for this comparison only. The first two columns are medians across 45 pairs. The last column is the median of the absolute percentage changes within pairs, relative to the primary window.

| Band | Primary (µV²) | Shifted (µV²) | Typical absolute change |
|---|---:|---:|---:|
| Mu | 182.77 | 174.51 | 25.3% |
| Beta | 199.21 | 199.49 | 16.7% |

The similar beta medians hide substantial changes in individual pairs. Positive and negative shifts can cancel across trials. The two windows overlap by 75%, so this comparison measures sensitivity to placement, not independent replication.

![Resting C3 trace and paired changes by run](../results/figures/07_baseline_shift.png)

**R11 pair 15** precedes a right-hand cue. Shifting later misses the deepest trough but includes part of the recovery. Central mu falls from 550.04 to 174.51 µV² and beta from 516.06 to 342.43 µV². Both intervals flag all three sites for voltage range and high-frequency power. With movement power held fixed, the larger primary denominator would make signed ERD more negative. Report the right-hand result with and without this pair.

## Does the previous hand matter?

The first rest in each run has no preceding movement. The remaining 42 rests split evenly by previous hand. Median primary beta at C3 was 203.85 µV² after left movement and 240.64 after right. At C4 it was 188.58 after left and 182.50 after right. With the shifted window C4 medians were 175.72 and 177.41 respectively, reversing that small difference.

![Resting beta by previous hand](../results/figures/08_previous_hand.png)

The curves show overlapping 1 s windows labeled by center. Shading marks the actual baseline interval. The curves cross and the C3 difference warrants checking previous-hand balance when comparing upcoming hands. These observations cannot establish a beta rebound or its duration. Only cue times are available.

## Review rules and next analysis

- All 45 pairs remain in the primary analysis. For each run, site and window, flag peak-to-peak voltage or 35–55 Hz power above the median plus three scaled median absolute deviations (scale 1.4826). Zero spread calls for review. Nine primary and six shifted pairs have at least one flag. These are screening indicators, not confirmed artifacts.
- Calculate future ERD per electrode using its own baseline. Compare windows on identical pairs before applying exclusions. Separately repeat with R11 pair 15 omitted and with pairs flagged in either rest or movement omitted. Document losses by hand and run. Movement screening is pending.
- [Baseline ledger](../results/baseline.csv) contains 270 rows, with zero-based EDF samples and exclusive stop indices. Each 320-sample window uses eleven linearly detrended 1 s periodic Hann segments stepped by 16 samples. Average the one-sided spectra and sum 1 Hz bins 8–12 for mu, 13–30 for beta and 35–55 for screening. SciPy 1.18.1. An independent direct FFT calculation reproduced all three powers on every row to rounding precision.
