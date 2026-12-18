"""Replay paired simulated Oz traces, then check the embedded calibration state machine."""
import csv
import subprocess

import matplotlib.pyplot as plt
import numpy as np

from calibrate_eye_thresholds import DEST, FS, decide, prepare
from pipeline_helpers import build

WAITS = (0, .5, 1, 1.5, 2, 3, 5)
RATIOS = (1, 1.25, 1.5, 2)
OUT = DEST / "settling"


def study(pairs):
    rows = []
    start = (5 + max(WAITS)) * FS
    for wait in WAITS:
        skip = int(wait*FS)
        for subject, pair in pairs.items():
            windows = [p[skip:skip+5*FS] for p in pair]
            a, b = [x.mean() for x in windows]
            threshold = np.sqrt(a*b)
            on, closed = [decide(p[start:], threshold) for p in pair]
            edges = np.diff(np.r_[0, on, 0])
            durations = (np.flatnonzero(edges < 0)-np.flatnonzero(edges > 0))/FS
            # Sensitivity check only. A high-power second is not a blink annotation.
            blocks = windows[0].reshape(5, FS).mean(1)
            drop = 1 - np.sqrt((blocks.sum()-blocks.max())/(4*a)) if a else 0
            rows.append(dict(wait=wait, subject=subject, opened=a, closed=b, ratio=b/a if a else 0,
                             threshold=threshold, open_on=on.mean(), closed_on=closed.mean(),
                             balanced=(1-on.mean()+closed.mean())/2, brief=int(sum(durations<=1)),
                             events=len(durations), threshold_drop=drop))
    return rows


def evaluate(rows):
    summary = []
    for wait in WAITS:
        group = [r for r in rows if r["wait"] == wait]
        for ratio in RATIOS:
            valid = [r for r in group if r["ratio"] >= ratio and r["ratio"] > 1]
            summary.append(dict(wait=wait, min_ratio=ratio, passed=len(valid), retry=len(group)-len(valid),
                                all_accuracy=np.mean([r["balanced"] for r in group]),
                                accepted_accuracy=np.mean([r["balanced"] for r in valid]),
                                accepted_open_on=np.mean([r["open_on"] for r in valid]),
                                accepted_closed_on=np.mean([r["closed_on"] for r in valid]),
                                accepted_brief=sum(r["brief"] for r in valid),
                                accepted_events=sum(r["events"] for r in valid)))
    return summary


def verify(pairs, rows):
    exe = build("calibration_runner", "EyeCalibration")
    inputs = np.concatenate([p[:6*FS] for pair in pairs.values() for p in pair])
    payload = str(len(pairs)) + "\n" + " ".join(map(str, inputs.tolist()))
    out = subprocess.run([exe], input=payload, text=True, stdout=subprocess.PIPE, check=True)
    actual = np.fromstring(out.stdout, sep=" ").reshape(-1, 2)
    expected = [[1, r["threshold"]] if r["ratio"] >= 1.25 else [0, 0] for r in rows]
    np.testing.assert_allclose(actual, expected, rtol=3e-6)
    print("Verified C++ decisions and thresholds:", len(expected))


def plot(summary, selected):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    fig.suptitle(f"Five seconds per eye state   |   {len(selected)} subjects   |   Evaluation from 10 s onward", fontsize=15)
    acc, passed, ratio, bursts = axes.flat
    base = [r for r in summary if r["min_ratio"] == 1]
    acc.plot(WAITS, [100*r["all_accuracy"] for r in base], "o-", color="#245880")
    acc.axvline(1, ls=":", color=".3")
    acc.set(title="Before validation • all subjects", xlabel="Settling time per state (s)",
            ylabel="Balanced accuracy (%)", ylim=(70,82))
    for value in RATIOS:
        series = [r for r in summary if r["min_ratio"] == value]
        passed.plot(WAITS, [r["passed"] for r in series], "o-", label=">1" if value==1 else f"≥{value:g}")
    passed.set(title="First-pass calibration by closed/open ratio", xlabel="Settling time per state (s)",
               ylabel="Subjects accepted", ylim=(55,110))
    passed.legend(ncol=4, fontsize=9)
    for r in selected:
        ratio.scatter(r["ratio"], 100*r["balanced"], s=19, alpha=.75,
                      color="#087960" if r["ratio"]>=1.25 else "#bc5120")
    ratio.axvline(1.25,color=".25",ls="--",label="1.25× minimum")
    ratio.set(title="One-second wait • green passes, orange retries", xlabel="Closed / open power (log scale)",
              xscale="log", ylabel="Balanced accuracy (%)")
    ratio.legend()
    valid = [r for r in selected if r["ratio"]>=1.25]
    counts = sorted(r["brief"] for r in valid)
    bursts.bar(range(len(counts)), counts, width=.9, color="#245880")
    bursts.set(title="Brief LED activations during R01 • accepted subjects",
               xlabel="Subjects sorted by count", ylabel="ON intervals lasting ≤1 s")
    fig.savefig(OUT / "settling.png", dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    pairs = prepare()
    rows = study(pairs)
    summary = evaluate(rows)
    selected = [r for r in rows if r["wait"] == 1]
    verify(pairs, selected)
    OUT.mkdir(exist_ok=True)
    for name, data in [("subjects", rows), ("summary", summary)]:
        with (OUT / f"{name}.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=data[0])
            writer.writeheader()
            writer.writerows(data)
    plot(summary, selected)
    print(next(r for r in summary if r["wait"] == 1 and r["min_ratio"] == 1.25))
    print("Threshold drops over 10% without strongest open second:",
          sum(r["threshold_drop"] > .1 for r in selected))
    print(OUT)
