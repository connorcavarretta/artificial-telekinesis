"""Rest-only baseline review. Run after run_experiment.py."""
import csv
import json
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from scipy.signal import welch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
CFG = json.loads((ROOT / "config/experiment.json").read_text())
FS = CFG["sampling_hz"]
SITES = CFG["electrodes"]
WINDOWS = CFG["baseline_s"]


def powers(x):
    f, psd = welch(x, fs=FS, window="hann", nperseg=FS, noverlap=FS-FS//10,
                   detrend="linear", scaling="density")
    np.testing.assert_equal(np.diff(f), 1)
    return {band: psd[..., (f >= lo) & (f <= hi)].sum(axis=-1)
            for band, (lo, hi) in CFG["bins_hz_inclusive"].items()}


def review(x, run, prev, cues, labels, rows):
    estimates = []
    for key, (a, b) in WINDOWS.items():
        lo, hi = [x.shape[-1] + round(t*FS) for t in (a, b)]
        if not 0 <= lo < hi <= x.shape[-1] or hi-lo != 2*FS:
            raise ValueError("Invalid rest window")
        y = x[..., lo:hi]
        p = powers(y)
        if any(np.any(~np.isfinite(v) | (v <= 0)) for v in p.values()):
            raise ValueError(f"{run}: invalid power")
        estimates.append([p["mu"], p["beta"]])
        span = np.ptp(y, axis=-1)
        flags = {}
        for name, v in [("range", span), ("high", p["high"])]:
            med = np.median(v, axis=0)
            mad = np.median(abs(v-med), axis=0)
            flags[name] = (mad == 0) | (v > med + 3*1.4826*mad)
        for i, cue in enumerate(cues):
            for j, ch in enumerate(SITES):
                rows.append(dict(run=run, pair=i+1, previous=prev[i], upcoming=labels[i],
                                 window=key, channel=ch, start=cue+round(a*FS),
                                 stop_exclusive=cue+round(b*FS), range_uV=span[i,j],
                                 **{k+"_uV2": round(v[i,j], 5) for k,v in p.items()},
                                 review=" ".join(k for k,v in flags.items() if v[i,j])))
    return np.array(estimates)


def plot(est, runs, example, previous, course):
    fig = Figure(figsize=(11, 7), layout="constrained")
    axes = fig.subplots(3, 1)
    colors = ["#14699a", "#b34d19"]
    ax = axes[0]
    ax.plot(np.arange(-example.size, 0)/FS, example, lw=.8, color="#26415a")
    for j, (key, (a,b)) in enumerate(WINDOWS.items()):
        ax.plot([a,b], [550-j*110]*2, lw=5, color=colors[j], label=key)
    ax.legend(loc="lower right", ncol=2)
    ax.set(xlim=(-4.2, 0), ylabel="C3 (µV)", xlabel="Seconds before cue (cue at 0)",
           title="R11 · pair 15    |    Two candidate windows over the same resting trace")
    for j, band in enumerate(["Mu", "Beta"]):
        ax = axes[j+1]
        for i, r in enumerate(runs):
            sl = slice(i*15, (i+1)*15)
            ratio = est[1,j,sl]/est[0,j,sl]
            ax.bar(np.arange(15)+i*15, 100*(ratio-1), color=colors[j])
            ax.axvline(i*15-.5, color="gray", lw=.5)
        ax.axhline(0, color="gray", lw=.7)
        ticks = [str(i+1) + ("\n"+run if i == 7 else "")
                 for run in runs for i in range(15)]
        ax.set(xticks=range(45), xticklabels=ticks, xlim=(-.5,44.5),
               ylabel=band+" change (%)", title="Shifted vs. primary   /   mean power across C3, Cz, C4")
        ax.tick_params(axis="x", labelsize=8)
    axes[-1].set_xlabel("Pair within run")
    fig.savefig(OUT/"figures/07_baseline_shift.png", dpi=130)

    fig = Figure(figsize=(10, 5), layout="constrained")
    axes = fig.subplots(1, 2, sharey=True)
    for j, ax in enumerate(axes):
        for k, hand in enumerate(["T1","T2"]):
            mask = previous == hand
            v = course[mask, j]
            t = np.arange(v.shape[-1])/10-3.7
            ax.plot(t, np.median(v, axis=0), color=colors[k],
                    label=["After left", "After right"][k]+f" (n={len(v)})")
        ax.axvspan(-3,-1, color="gray", alpha=.12, label="Primary baseline")
        ax.set(title=["C3 · left hemisphere","C4 · right hemisphere"][j],
               xlabel="Window center relative to cue (s)")
        ax.grid(alpha=.2)
    axes[0].set_ylabel("Median beta power (µV²)")
    axes[0].legend(fontsize=9)
    fig.suptitle("S001   /   Rest after each hand movement   •   1 s windows", weight="bold")
    fig.savefig(OUT/"figures/08_previous_hand.png", dpi=130)


def main():
    rows, estimates, previous, courses = [], [], [], []
    runs = sorted(CFG["counts"])
    for run in runs:
        with np.load(ROOT/"data"/f"{CFG['subject']}{run}.npz") as z:
            names = z["channels"].tolist()
            x = z["rest_uV"][:, [names.index(c.upper()) for c in SITES]]
            labels = z["movement_labels"]
            prev = [""] + labels[:-1].tolist()
            previous.extend(prev)
            np.testing.assert_equal(z["cue_sample"]-z["rest_start"], x.shape[-1])
            np.testing.assert_equal(z["sampling_hz"], FS)
            estimates.append(review(x, run, prev, z["cue_sample"], labels, rows))
            segments = np.lib.stride_tricks.sliding_window_view(x[:, [0,2]], FS, axis=-1)
            courses.append(powers(segments[..., ::FS//10, :])["beta"])
            if run == "R11":
                example = x[14,0]
    with (OUT/"baseline.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    est = np.concatenate(estimates, axis=2)
    previous = np.array(previous)
    plot(est.mean(axis=-1), runs, example, previous, np.concatenate(courses))
    print("Median central power by window and band", np.median(est.mean(-1), axis=2))
    print("Median absolute paired shift (%)",
          np.median(abs(est[1].mean(-1)/est[0].mean(-1)-1)*100, axis=1))
    print("R11 pair 15", est[:,:,-1].mean(-1))
    for hand in ["T1","T2"]:
        print(hand, np.median(est[:,1][:,previous == hand], axis=1))


if __name__ == "__main__":
    main()
