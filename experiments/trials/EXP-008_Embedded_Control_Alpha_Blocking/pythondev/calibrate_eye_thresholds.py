"""Calibrate a geometric-mean threshold per subject using paired simulated Oz traces."""
import argparse
import csv

import matplotlib.pyplot as plt
import numpy as np

from compare_eye_thresholds import CACHE, CMAP, FS, OUT, RUNS, collect
from tune_led_control import simulate

DEST = OUT / "calibration"
SECONDS = np.array([1, 2, 3, 5, 8, 10, 15, 20, 25, 30])
FIXED = (199.5, 600)
COMMON = int(SECONDS.max())


def decide(power, threshold):
    # The LED is ON exactly when the last 0.5 seconds were all above threshold.
    # Start OFF at each test boundary. Upstream causal power estimation continues.
    i = np.arange(len(power))
    last_low = np.maximum.accumulate(np.where(power < threshold, i, -1))
    return i - last_low >= round(.5 * FS)


def score(pair, threshold, start):
    opened, closed = [decide(p[start*FS:], threshold) for p in pair]
    return np.array([1-opened.mean(), closed.mean()])


def write_csv(name, rows):
    with (DEST / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def analyze(pairs):
    details, summaries = [], []
    for secs in SECONDS:
        records = []
        for subject, pair in pairs.items():
            a, b = [p[:secs*FS].mean() for p in pair]
            threshold = np.sqrt(a*b)
            row = dict(subject=subject, seconds_each=secs, open_mean=a, closed_mean=b,
                       threshold_uv2=threshold, closed_higher=int(b > a))
            for name, value in [("personal", threshold), ("fixed199_5", FIXED[0]), ("fixed600", FIXED[1])]:
                for window, start in [("remaining", secs), ("common", COMMON)]:
                    scores = score(pair, value, start)
                    prefix = f"{name}_{window}_"
                    row[prefix+"open"] = scores[0]
                    row[prefix+"closed"] = scores[1]
                    row[prefix+"balanced"] = scores.mean()
            records.append(row)
        details.extend(records)
        summary = dict(seconds_each=secs, subjects=len(records),
                       median_threshold=np.median([r["threshold_uv2"] for r in records]),
                       closed_not_higher=sum(1-r["closed_higher"] for r in records))
        for key in records[0]:
            if key.startswith(("personal_", "fixed")):
                summary[key] = np.mean([r[key] for r in records])
        summaries.append(summary)
        print(secs, *(f"{summary[k]:.2%}" for k in ("personal_remaining_open",
              "personal_remaining_closed", "personal_remaining_balanced", "personal_common_balanced")),
              summary["closed_not_higher"])
    write_csv("subjects.csv", details)
    write_csv("summary.csv", summaries)
    best = max(summaries, key=lambda r: r["personal_common_balanced"])
    print(best)
    return summaries, [r for r in details if r["seconds_each"] == best["seconds_each"]]


def load(refresh):
    if refresh or not CACHE.exists():
        return collect()
    with np.load(CACHE) as data:
        return dict(data)


def prepare(refresh=False):
    DEST.mkdir(parents=True, exist_ok=True)
    data = load(refresh)
    subjects = sorted({k[:4] for k in data})
    pairs = {s: tuple(data[s+r] for r in RUNS) for s in subjects}
    for subject, pair in pairs.items():
        for p in pair:
            if len(p) <= COMMON*FS or not np.isfinite(p).all() or np.any(p < 0):
                raise ValueError(subject)
    return pairs


def plots(pairs, summaries, chosen, subject):
    secs = int(chosen[0]["seconds_each"])
    n = len(chosen)
    blue, green, orange = "#205b93", "#007969", "#bc5027"
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    fig.suptitle(f"Geometric-mean calibration   |   {n} subjects   •   simulated Oz power", fontsize=16)
    acc, shared, spread, gain = axes.flat
    for ax, window in [(acc, "remaining"), (shared, "common")]:
        if ax is acc:
            lines = [("personal_remaining_open", "Open", blue), ("personal_remaining_closed", "Closed", green),
                     ("personal_remaining_balanced", "Balanced", orange)]
        else:
            lines = [("personal_common_balanced", "Personalized", orange),
                     ("fixed199_5_common_balanced", "199.5 µV²", blue),
                     ("fixed600_common_balanced", "600 µV²", green)]
        for key, label, color in lines:
            ax.plot(SECONDS, [100*r[key] for r in summaries], "o-", ms=4, label=label, color=color)
        ax.axvline(secs, ls=":", color=".4")
        ax.set(title="All remaining samples" if ax is acc else f"Same test segment • {COMMON} s to end",
               ylabel="Accuracy (%)" if ax is acc else "Balanced accuracy (%)",
               xlabel="Calibration seconds per eye state", ylim=(45,100) if ax is acc else (58,82))
        ax.grid(axis="y", alpha=.2)
        ax.legend(ncol=3, fontsize=8, loc="lower right")
    thresholds = np.array([r["threshold_uv2"] for r in chosen])
    spread.hist(thresholds, bins=np.geomspace(thresholds.min(),thresholds.max(),20), color=blue)
    spread.axvline(np.median(thresholds), ls="--", color=orange, label=f"Median {np.median(thresholds):.1f} µV²")
    spread.set(xscale="log", title=f"Personal thresholds • {secs} s per state",
               xlabel="Power threshold (µV², log scale)", ylabel="Subjects")
    spread.legend()
    diff = 100*np.array([r["personal_remaining_balanced"]-r["fixed199_5_remaining_balanced"] for r in chosen])
    order = np.argsort(diff)
    gain.bar(np.arange(n), diff[order], width=1, color=np.where(diff[order]>=0,green,orange))
    gain.axhline(0, color=".3", lw=.8)
    gain.set(title=f"Personalized vs. 199.5 µV² • after {secs} s", xlabel="Subjects sorted by change",
             ylabel="Balanced accuracy change (points)")
    print("Better, tied, worse:", sum(diff>0), sum(diff==0), sum(diff<0))
    fig.savefig(DEST / "duration.png", dpi=130)
    plt.close(fig)

    fig, axes = plt.subplots(1,2,figsize=(13,7), layout="constrained")
    fig.suptitle(f"{n} subjects   |   {secs} s calibration per state   |   Gray = calibration, blue = off, green = on")
    for j, ax in enumerate(axes):
        width = max(len(p[j]) for p in pairs.values())
        grid = np.full((n,width), np.nan)
        for i, row in enumerate(chosen):
            p = pairs[row["subject"]][j][secs*FS:]
            led = decide(p, row["threshold_uv2"])
            np.testing.assert_array_equal(led, simulate(FS, p, row["threshold_uv2"], .5, immediate=True))
            grid[i,secs*FS:secs*FS+len(p)] = led
        ax.imshow(grid, cmap=CMAP, interpolation="nearest", aspect="auto",
                  extent=(0,width/FS,n+.5,.5), vmin=0,vmax=1)
        ax.axvspan(0,secs,color=".8")
        idx = np.arange(0,n,12)
        ax.set_yticks(idx+1, np.array(list(pairs))[idx])
        ax.set(title=["R01 • Eyes open • target OFF", "R02 • Eyes closed • target ON"][j],
               xlabel="Recording time (s)   •   White = recording ended")
    fig.savefig(DEST / "timeline.png", dpi=130)
    plt.close(fig)

    row = next(r for r in chosen if r["subject"] == subject)
    print(subject, row)
    threshold = row["threshold_uv2"]
    fig, axes = plt.subplots(2,1,figsize=(11,6),layout="constrained")
    fig.suptitle(f"{subject}   |   Threshold {threshold:.1f} µV²   •   Gray = calibration, green strip = LED on")
    for j, (ax,p) in enumerate(zip(axes,pairs[subject])):
        t = np.arange(len(p))/FS
        ax.axvspan(0,secs,color=".87")
        ax.plot(t,p,color=blue,lw=1)
        ax.axhline(threshold,color=orange,ls="--")
        led = decide(p[secs*FS:],threshold)
        ax.pcolormesh(np.arange(secs*FS,len(p)+1)/FS, [.92,1], led[None,:],
                      transform=ax.get_xaxis_transform(), cmap=CMAP, vmin=0,vmax=1)
        ax.set(title=f"{RUNS[j]} • Eyes {['open','closed'][j]}   |   LED on {led.mean():.1%} of test time",
               xlabel="Recording time (s)", ylabel="Power (µV²)", xlim=(0,len(p)/FS),
               ylim=(0,max(threshold,p.max())*1.15))
    fig.savefig(DEST / f"{subject}.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Rebuild C++ and regenerate simulated traces")
    parser.add_argument("--subject", default="S001", help="Subject for the detailed plot")
    args = parser.parse_args()
    pairs = prepare(args.refresh)
    if args.subject not in pairs:
        parser.error("Unknown subject")
    print("Seconds per state | open | closed | balanced | common balanced | reversed pairs")
    summaries, chosen = analyze(pairs)
    plots(pairs, summaries, chosen, args.subject)
    print(DEST)
