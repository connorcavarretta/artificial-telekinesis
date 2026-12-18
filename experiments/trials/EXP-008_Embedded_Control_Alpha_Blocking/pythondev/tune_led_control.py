"""Tune an Oz alpha-power LED controller on paired PhysioNet baseline recordings."""
import csv
import argparse
import subprocess

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap

from pipeline_helpers import BIN, DEFAULT_EDF, build, open_eeg

OUT = BIN / "led_control"
ROOT = DEFAULT_EDF.parents[1]
THRESHOLDS = np.geomspace(10, 10000, 121).round(1)
DELAYS = np.arange(0, 3.01, .125)


def recordings():
    exe = build("power_runner", "BandpassFilter", "PowerEstimator")
    data = {}
    for folder in sorted(ROOT.glob("S[0-9][0-9][0-9]")):
        subject = folder.name
        pair = []
        for run in ("R01", "R02"):
            with open_eeg(folder / f"{subject}{run}.edf", "Oz") as (raw, channel):
                rate = raw.info["sfreq"]
                x = raw.get_data(picks=[channel], units="uV")[0].astype(np.float32)
            # One block per run. A fresh process resets both C++ states.
            payload = f"{rate} 8 13 0.5\n{len(x)}\n" + " ".join(map(str, x.tolist())) + "\n"
            result = subprocess.run([exe], input=payload, text=True, stdout=subprocess.PIPE, check=True)
            power = np.fromstring(result.stdout, sep=" ")[1::2]
            if len(power) != len(x) or not np.isfinite(power).all() or np.any(power < 0):
                raise ValueError(f"Invalid power for {subject}{run}")
            pair.append((rate, power))
        data[subject] = pair
        if len(data) % 10 == 0:
            print(f"Processed {len(data)} subjects", flush=True)
    if len(data) < 2:
        raise ValueError("Need at least two paired subjects")
    return data


def simulate(rate, power, threshold, delay, immediate=False):
    """Start OFF. A change needs N consecutive samples requesting the opposite state."""
    required = max(1, round(rate * delay))
    state = False
    count = 0
    led = np.empty(len(power), bool)
    for i, requested in enumerate(power >= threshold):
        count = count + 1 if requested != state else 0
        if count == required or (immediate and state and not requested):
            state = not state
            count = 0
        led[i] = state
    return led


def sweep(rate, power, immediate=False):
    """Compute ON fractions for all delays using runs of identical requests."""
    required = np.maximum(1, np.rint(rate * DELAYS).astype(int))[:, None]
    fractions = np.empty((len(DELAYS), len(THRESHOLDS)))
    for j, threshold in enumerate(THRESHOLDS):
        request = power >= threshold
        starts = np.r_[0, np.flatnonzero(request[1:] != request[:-1]) + 1]
        lengths = np.diff(np.r_[starts, len(power)])
        # A short run leaves the prior state unchanged. Index zero means initial OFF.
        if immediate:
            fractions[:, j] = np.maximum(lengths[request[starts]] - required + 1, 0).sum(1) / len(power)
            continue
        valid = lengths >= required
        last = np.maximum.accumulate(valid * np.arange(1, len(starts) + 1), axis=1)
        states = np.r_[False, request[starts]][last]
        changes = np.diff(states.astype(int), axis=1, prepend=0)
        # Each transition contributes its signed duration to the end of the run.
        fractions[:, j] = (changes * (len(power) - starts - required + 1)).sum(1) / len(power)
    return fractions


def choose(scores):
    # Row-major order breaks ties in favor of the shortest delay.
    i, j = np.unravel_index(scores.argmax(), scores.shape)
    return THRESHOLDS[j], DELAYS[i]


def plot_subject(subject, pair, settings, traces):
    fig, axes = plt.subplots(2, 1, figsize=(12, 6), layout="constrained")
    threshold, delay = settings
    fig.suptitle(f"{subject}   •   {OUT.name.replace('_', ' ')}   •   Oz alpha power   |   {threshold:g} µV²   |   {delay:g} s persistence")
    for ax, (rate, power), led, label in zip(axes, pair, traces, ["R01 • Eyes open", "R02 • Eyes closed"]):
        time = np.arange(len(power)) / rate
        ax.plot(time, power, color="#235588", lw=1, label="Power")
        ax.axhline(threshold, color="#bb5122", ls="--", label="Threshold")
        ax.fill_between(np.arange(len(led)+1)/rate, 0, 1, where=np.r_[led, led[-1]],
                        transform=ax.get_xaxis_transform(), step="post", alpha=.18, color="green")
        ax.pcolormesh(np.arange(len(led)+1)/rate, [.94, 1], led[None, :], vmin=0, vmax=1,
                      cmap=ListedColormap(["#d4dae1", "#00825f"]), transform=ax.get_xaxis_transform())
        ax.set(title=f"{label}   •   LED on {led.mean():.1%}", ylabel="Power (µV²)",
               xlim=(0, len(power)/rate), ylim=(0, max(threshold, power.max())*1.15))
    axes[-1].set_xlabel("Seconds   •   Green bar = LED on    /    Gray = off    /    Dashed line = threshold")
    fig.savefig(OUT / f"{subject}.png", dpi=115)
    plt.close(fig)



def summarize(data, settings, results, mean):
    threshold, delay = settings
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), layout="constrained")
    fig.suptitle(f"{len(data)} subjects   •   {OUT.name.replace('_', ' ')}   •   Oz 8–13 Hz   |   {threshold:g} µV²   |   {delay:g} s persistence")
    for run, title in enumerate(["R01 • Eyes open", "R02 • Eyes closed"]):
        ax = axes[run]
        rows = [pair[run] for pair in results]
        width = max(map(len, rows))
        matrix = np.full((len(data), width), np.nan)
        for i, row in enumerate(rows):
            matrix[i, :len(row)] = row
        im = ax.imshow(matrix, aspect="auto", interpolation="nearest", extent=(0, width/160, len(rows)+.5, .5),
                       cmap=ListedColormap(["#dde4ec", "#00825f"]), vmin=0, vmax=1)
        ax.set(title=f"{title}    |    LED on {np.mean([r.mean() for r in rows]):.1%} of time",
               ylabel="Subject", xlabel="Seconds    •    Green = on    /    Gray = off    /    White = recording ended")
        ticks = np.arange(0, len(data), 15)
        ax.set_yticks(ticks+1, np.array(list(data))[ticks])
    ax = axes[2]
    im = ax.pcolormesh(THRESHOLDS, DELAYS, mean*100, shading="nearest", cmap="viridis")
    ax.scatter(threshold, delay, marker="*", s=160, color="white", edgecolor="black")
    ax.set(xscale="log", xlabel="Power threshold (µV²)", ylabel="Persistence (s)",
           title="Mean balanced accuracy across all subjects • star marks selected settings")
    fig.colorbar(im, ax=ax, label="Accuracy (%)")
    fig.savefig(OUT / "overview.png", dpi=155)
    plt.close(fig)


def analyze(data, immediate=False, detail="S001"):
    global OUT
    mode = "immediate_off" if immediate else "symmetric"
    OUT = BIN / "led_control" / mode
    print(mode)
    OUT.mkdir(exist_ok=True)
    if any(rate != 160 for pair in data.values() for rate, _ in pair):
        raise ValueError("Timeline assumes the dataset's 160 Hz sample rate")
    fractions = np.array([[sweep(*record, immediate) for record in pair] for pair in data.values()])
    scores = (1 - fractions[:, 0] + fractions[:, 1]) / 2
    mean = scores.mean(0)
    settings = choose(mean)
    print("Full cohort (uV^2, seconds):", settings, "balanced accuracy", mean.max(),
          "without persistence", mean[0].max(), flush=True)
    results, held = [], []
    with (OUT / "subjects.csv").open("w", newline="") as f, (OUT / "transitions.csv").open("w", newline="") as g:
        summary, events = csv.writer(f), csv.writer(g)
        summary.writerow(["subject", "R01_on_fraction", "R02_on_fraction", "balanced_accuracy",
                          "held_out_threshold", "held_out_seconds", "held_out_R01_on", "held_out_R02_on"])
        events.writerow(["subject", "run", "time_s", "new_state"])
        for i, (subject, pair) in enumerate(data.items()):
            train = np.delete(scores, i, axis=0).mean(0)
            fold = choose(train)
            held.append([simulate(*record, *fold, immediate).mean() for record in pair])
            traces = [simulate(*record, *settings, immediate) for record in pair]
            results.append(traces)
            a, b = [r.mean() for r in traces]
            np.testing.assert_allclose((1-a+b)/2, scores[i].flat[mean.argmax()], atol=1e-12)
            summary.writerow([subject, a, b, (1-a+b)/2, *fold, *held[-1]])
            for run, ((rate, _), led) in enumerate(zip(pair, traces), 1):
                for index in np.flatnonzero(np.diff(led, prepend=False)):
                    events.writerow([subject, f"R0{run}", index/rate, "ON" if led[index] else "OFF"])
            if subject == detail:
                plot_subject(subject, pair, settings, traces)
    a, b = np.mean(held, axis=0)
    print("Held-out R01 ON, R02 ON, balanced accuracy:", a, b, (1-a+b)/2)
    print("Fixed setting R01 ON, R02 ON:", np.mean([[r.mean() for r in p] for p in results], axis=0))
    print("Subjects with R01 activations:", sum(p[0].any() for p in results))
    print("Subjects with no R02 activations:", sum(not p[1].any() for p in results))
    summarize(data, settings, results, mean)
    print(OUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", default="S001", help="Subject for detailed plots")
    args = parser.parse_args()
    data = recordings()
    if args.subject not in data:
        parser.error("Unknown subject")
    for immediate in (False, True):
        analyze(data, immediate, args.subject)

