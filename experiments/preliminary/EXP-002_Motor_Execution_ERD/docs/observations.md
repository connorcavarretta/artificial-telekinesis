# S001 epoch review

All 45 rest–movement pairs passed the timing and reconstruction checks. Each run contains 19,920 annotated samples per channel followed by 80 unannotated zero samples. We left out only that final half second. All values were finite and no channel was constant throughout any epoch.

![Cue sequence](../results/figures/01_timeline.png)

## Where to look first

![Peak-to-peak voltage](../results/figures/02_voltage_ranges.png)

**R11, pair 15** has the largest resting range at all three central sites. C3 spans 960 µV, Cz 953 µV and C4 918 µV. A sudden downward shift around 2.8 seconds before the cue and subsequent recovery appear across frontal, central and posterior traces. This overlaps the proposed −3 to −1 s baseline. Check how much this pair influences the right-hand estimate when selecting the baseline.

**R07, pairs 3 and 6** show large frontal swings during left and right movement respectively. Fp1 spans 1,046 and 1,074 µV. The smaller central excursions and frontal prominence warrant checking for ocular contamination. The traces alone cannot identify the cause.

![Three largest ranges across all channels](../results/figures/06_extremes.png)

## Full central traces

Each row shows the complete preceding rest and cued movement on a common voltage scale. Zero marks the instruction, not measured muscle onset. The letter identifies the cued hand. Use the run and row number to locate both epochs in the [ledger](../results/epochs.csv).

- [R03 — pairs 1–15](../results/figures/03_R03_pairs.png)
- [R07 — pairs 1–15](../results/figures/04_R07_pairs.png)
- [R11 — pairs 1–15](../results/figures/05_R11_pairs.png)

All pairs remain available. Peak-to-peak voltage describes the entire waveform and cannot establish a change in mu or beta power.
