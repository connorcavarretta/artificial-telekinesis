"""End-to-end desktop replay of the four embedded classes on simulated Oz recordings."""
import csv
import subprocess
from concurrent.futures import ThreadPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import butter, sosfilt

import simulate_olimex_hero as hw
from compare_eye_thresholds import CMAP, RUNS
from test_power_estimator import estimate_power
from calibrate_eye_thresholds import decide

FS = hw.FS
OUT = hw.OUT / "eye_pipeline"


def replay(job):
    exe, folder = job
    reference, chunks = [], []
    for run in RUNS:
        with hw.open_eeg(folder / f"{folder.name}{run}.edf", "Oz") as (raw, ch):
            if raw.info["sfreq"] != FS:
                raise ValueError(folder)
            x = raw.get_data(picks=[ch], units="uV")[0]
        adc = hw.acquire(x, 2848, 3)[1].astype(np.float32)
        chunks.append(f"{len(adc)}\n" + " ".join(map(str, adc.tolist())))
        filtered = sosfilt(butter(1, [8, 13], fs=FS, btype="bandpass", output="sos"), adc)
        reference.append(estimate_power(filtered, FS, .5))

    output = subprocess.run([exe], input="\n".join(chunks)+"\n", stdout=subprocess.PIPE,
                            text=True, check=True).stdout.splitlines()
    a, b = [p[FS:6*FS].mean() for p in reference]
    accepted = output[0] != "retry"
    if accepted != (a > 0 and b >= 1.25*a):
        raise ValueError(f"Calibration mismatch: {folder.name}")
    row = dict(subject=folder.name, status="ready" if accepted else "retry",
               ratio=b/a, threshold=None, open_accuracy=None, closed_accuracy=None,
               balanced=None, samples=0, disagreements=0, brief=0, activations=0)
    traces = []
    if accepted:
        row["threshold"] = float(output[0])
        expected = np.sqrt(a*b)
        np.testing.assert_allclose(row["threshold"], expected, rtol=1e-4)
        for i, power in enumerate(reference):
            led = np.frombuffer(output[i+1].encode(), dtype="S1") == b"1"
            predicted = decide(power[6*FS:], expected)
            if led.shape != predicted.shape:
                raise ValueError(folder)
            row["samples"] += len(led)
            row["disagreements"] += int(np.count_nonzero(led != predicted))
            traces.append(led)
        row["open_accuracy"] = 1-traces[0].mean()
        row["closed_accuracy"] = traces[1].mean()
        row["balanced"] = (row["open_accuracy"] + row["closed_accuracy"])/2
        edge = np.diff(np.r_[0,traces[0],0])
        durations = np.flatnonzero(edge<0)-np.flatnonzero(edge>0)
        row["brief"] = int(sum(durations <= FS))
        row["activations"] = len(durations)
    return row, traces


def run():
    OUT.mkdir(exist_ok=True)
    exe = hw.build("eye_pipeline_runner", "BandpassFilter", "PowerEstimator", "EyeCalibration", "EyeController")
    folders = sorted(hw.ROOT.glob("S[0-9][0-9][0-9]"))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(replay, [(exe, p) for p in folders]))
    rows = [r for r, _ in results]
    with (OUT/"subjects.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    np.savez(OUT/"states.npz", **{r["subject"]+run:led for r,t in results for run,led in zip(RUNS,t)})
    return results


def report(results):
    ready = [r for r,t in results if t]
    print(len(ready), "accepted of", len(results))
    for k in ("open_accuracy","closed_accuracy","balanced","threshold"):
        values = [r[k] for r in ready]
        print(k, "mean", np.mean(values), "median", np.median(values))
    for k in ("samples","disagreements","brief","activations"):
        print(k, sum(r[k] for r in ready))
    print(results[0][0])
    fig, axes = plt.subplots(2, 2, figsize=(12,9), layout="constrained",
                             gridspec_kw={"height_ratios":[2,1]})
    fig.suptitle(f"Compiled eye controller   |   {len(ready)} ready, {len(results)-len(ready)} retry\n"
                 "Blue = LED off    •    Green = LED on    •    Gray = retry    •    White = recording ended")
    for i, ax in enumerate(axes[0]):
        width = max(len(t[i]) for _,t in results if t)
        grid = np.full((len(results),width),np.nan)
        for j, (_, traces) in enumerate(results):
            if traces:
                grid[j,:len(traces[i])] = traces[i]
            else:
                ax.axhspan(j+.5,j+1.5,color="#a4a5aa",lw=0)
        ax.imshow(grid, cmap=CMAP, interpolation="nearest", aspect="auto", vmin=0,vmax=1,
                  extent=(6,6+width/FS,len(results)+.5,.5))
        ticks = np.arange(0,len(results),12)
        ax.set_yticks(ticks+1, [results[k][0]["subject"] for k in ticks])
        ax.set(title=["R01 • Eyes open","R02 • Eyes closed"][i],xlabel="Recording time (s)")
    ax, hist = axes[1]
    scores = [100*np.mean([r[k] for r in ready]) for k in ("open_accuracy","closed_accuracy","balanced")]
    bars = ax.barh(["Open","Closed","Balanced"],scores,color=["#3977a8","#066453","#515572"])
    ax.bar_label(bars,fmt="%.2f%%",padding=4)
    ax.set(xlim=(0,105),xlabel="Mean accuracy (%)", title="Subjects who passed calibration")
    hist.hist([100*r["balanced"] for r in ready], bins=np.arange(0,101,5),color="#515572")
    hist.set(xlabel="Balanced accuracy (%)",ylabel="Subjects", title="Individual results")
    fig.savefig(OUT/"cohort.png", dpi=130)
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    report(run())
