"""Compare LED decisions with R01/R02 recording labels after simulated acquisition."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

import simulate_olimex_hero as hw
from tune_led_control import simulate

FS = hw.FS
OUT = hw.OUT / "thresholds"
CACHE = OUT / "oz_2848x_3v.npz"


def collect():
    OUT.mkdir(parents=True, exist_ok=True)
    exe = hw.build("power_runner", "BandpassFilter", "PowerEstimator")

    def process(path):
        with hw.open_eeg(path, "Oz") as (raw, ch):
            if raw.info["sfreq"] != FS:
                raise ValueError(path)
            x = raw.get_data(picks=[ch], units="uV")[0]
        _, adc, _ = hw.acquire(x, 2848, 3)
        return path.stem, hw.pipeline(exe, adc)[1]

    paths = [p / f"{p.name}{run}.edf" for p in sorted(hw.ROOT.glob("S[0-9][0-9][0-9]"))
             for run in ("R01", "R02")]
    with ThreadPoolExecutor(4) as pool:
        power = dict(pool.map(process, paths))
    np.savez(CACHE, **power)
    return power


OPEN, CLOSED = "#d4e6f6", "#066453"
CMAP = ListedColormap([OPEN, CLOSED])
RUNS = ("R01", "R02")


def compare(power, subject, threshold):
    subjects = sorted({key[:4] for key in power})
    if subject not in subjects:
        raise ValueError("Unknown subject")
    levels = (199.5, threshold)
    states = {k: [simulate(FS, p, level, .5, immediate=True) for level in levels]
              for k, p in power.items()}
    folder = OUT / f"{threshold:g}"
    folder.mkdir(exist_ok=True)
    with (folder / "results.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["recording", "threshold_uv2", "mean_power_uv2", "closed_fraction", "activations"])
        for k, pair in states.items():
            for level, led in zip(levels, pair):
                writer.writerow([k, level, power[k].mean(), led.mean(), np.count_nonzero(np.diff(led.astype(int), prepend=0)==1)])

    title = "Light blue = open / LED off      •      Dark green = closed / LED on"
    fig, axes = plt.subplots(4, 2, figsize=(12, 6), layout="constrained",
                             gridspec_kw={"height_ratios": [4, .6, .6, .6]})
    fig.suptitle(f"{subject}   |   Simulated Oz power and eye-state estimates\n{title}")
    for j, run in enumerate(RUNS):
        key = subject + run
        p = power[key]
        ax = axes[0, j]
        ax.plot(np.arange(len(p))/FS, p, color="#234876", lw=1)
        for level, color in zip(levels, ["#9254ab", "#de5617"]):
            ax.axhline(level, ls="--", color=color, label=f"{level:g} µV²")
        ax.set(title=["R01 • Eyes open", "R02 • Eyes closed"][j], ylabel="Power (µV²)",
               xlim=(0,len(p)/FS), ylim=(0,max(p.max(),*levels)*1.18))
        ax.legend(ncol=2, fontsize=9)
        for i, led in enumerate([np.full(len(p), j), *states[key]]):
            ax = axes[i+1,j]
            ax.pcolormesh(np.arange(len(p)+1)/FS, [0,1], led[None,:], cmap=CMAP, vmin=0,vmax=1)
            ax.set_yticks([.5], ["Run label" if not i else f"{levels[i-1]:g} µV²"])
            if i:
                ax.set_title(f"LED on {led.mean():.1%}", fontsize=10, loc="right")
            if i < 2:
                ax.set_xticks([])
            else:
                ax.set_xlabel("Time in recording (s)")
        print(key, p.mean(), [led.mean() for led in states[key]])
    fig.savefig(folder / f"{subject}.png", dpi=130)
    plt.close(fig)

    fig, axes = plt.subplots(2,2, figsize=(12,8), layout="constrained")
    fig.suptitle(f"{len(subjects)} subjects   |   Simulated LED state by recording\n{title}   •   White = run ended")
    for i, level in enumerate(levels):
        on = []
        for j, run in enumerate(RUNS):
            traces = [states[s+run][i] for s in subjects]
            on.append(np.mean([x.mean() for x in traces]))
            matrix = np.full((len(subjects),max(map(len,traces))), np.nan)
            for index, led in enumerate(traces):
                matrix[index,:len(led)] = led
            ax = axes[i,j]
            ax.imshow(matrix, cmap=CMAP, vmin=0, vmax=1, aspect="auto", interpolation="nearest",
                      extent=(0,matrix.shape[1]/FS,len(subjects)+.5,.5))
            ticks = np.arange(0,len(subjects),20)
            ax.set_yticks(ticks+1, np.array(subjects)[ticks])
            ax.set(title=f"{level:g} µV²   |   {['R01 open','R02 closed'][j]}   |   LED on {on[-1]:.1%}",
                   xlabel="Time in recording (s)")
        print(level, on, "balanced accuracy", (1-on[0]+on[1])/2)
    fig.savefig(folder / "cohort.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", default="S001")
    parser.add_argument("--threshold", type=float, default=600)
    parser.add_argument("--reuse", action="store_true", help="Use previously simulated power traces")
    args = parser.parse_args()
    if args.reuse:
        with np.load(CACHE) as archive:
            data = dict(archive)
    else:
        data = collect()
    compare(data, args.subject, args.threshold)
