# S001 · Time-frequency review

Both hands show central mu and beta reductions during cued movement. C4 has the larger mean mu drop for both hands. The expected left/right reversal is missing in the aggregate.

![Six time-frequency maps](../results/figures/09_time_frequency.png)

Read across a row to compare electrodes, then down a column to compare hands. Solid lines mark cue onset and offset. Dashed lines bound the reference and comparison intervals. Dotted lines separate the 8–12 Hz mu and 13–30 Hz beta bins. Blue means less power than the same frequency at rest. Red means more. The common scale saturates at ±4 dB.

![Band time courses](../results/figures/10_band_courses.png)

The purple C4 mu curve reaches its lowest movement value near +0.8 s for left (−2.76 dB) and +1.0 s for right (−2.93 dB). These are descriptive minima of overlapping one-second windows. Neither the 0.2 s difference nor the initial rise establishes neural reaction time. The window centered on zero includes half a second from each side of the cue.

## Sustained movement

Mean change in band power in dB, using windows entirely within +1 to +3 s.

| Hand | Band | C3 | Cz | C4 |
|---|---|---:|---:|---:|
| Left | Mu | −0.75 | −0.55 | −1.38 |
| Right | Mu | −0.62 | −0.55 | −0.90 |
| Left | Beta | −0.69 | −0.10 | −0.40 |
| Right | Beta | −0.58 | −0.20 | −0.93 |

- Left mu favors contralateral C4 in all three runs. Right mu favors contralateral C3 only in R11. Using the shifted reference brings right mu close to a tie (C3 −0.566, C4 −0.571 dB). Omitting R11 pair 15 leaves a larger right-hand drop at C4 (C3 −0.46, C4 −0.84 dB).
- Both primary beta averages favor the same side as the moving hand. Left beta switches ordering with the shifted baseline, and the ordering varies by run. This is weak evidence for hand identity.
- During the first two seconds of subsequent rest, all six mean beta changes remain negative. The curves sometimes cross above baseline later. A short, variably timed rebound could be obscured by cue alignment and averaging.

## Interpretation

A weaker central rhythm during execution is compatible with sensorimotor engagement. Movement includes planning, descending commands and sensory input from the hand. Scalp power cannot identify a specific neuronal mechanism or distinguish these contributions. [Derambure et al.](https://pubmed.ncbi.nlm.nih.gov/10093818/) observed that early contralateral changes could become bilateral during execution. That possibility alone cannot explain the C4 preference here. Check posterior alpha, visual cue effects and movement artifacts before attributing it to hand control.

## Reproduction and checks

Run the [README commands](../README.md). [Spectra](../results/spectra.npz) store single-trial linear power density in µV²/Hz, ordered pair × site × frequency × time, with labels and coordinates. [Summary CSV](../results/time_frequency.csv) contains per-run and equally weighted run means for the primary, shifted and omission analyses.

- Use detrended 1 s periodic Hann windows every 100 ms at 160 Hz, with 1 Hz bins from 4 through 40 Hz. Each plotted point covers ±0.5 s. The 100 ms spacing does not give independent 100 ms estimates.
- For each trial and channel, convert each frequency's power to dB and subtract its mean dB across the 11 windows wholly inside −3 to −1 s. For band curves, sum linear power first and then apply the same log normalization. This geometric reference centers resting dB on zero. The planned percentage ERD uses arithmetic mean linear powers, a different statistic.
- Average within hand and run, then weight runs equally. No artifact exclusions in primary plots. Through +3.6 s all 45 pairs contribute. Later centers need samples from the following same-run T0, so the three final trials drop out (21 per hand remain). The change in sample composition may affect the transition. Subsequent rest also serves as the next pair's baseline.
- Checked all 540 baseline band values against the earlier ledger. Direct FFT checks at five time centers across the runs reproduced the available spectral bins, including windows spanning cue boundaries. Only the final trials lack subsequent rest.
