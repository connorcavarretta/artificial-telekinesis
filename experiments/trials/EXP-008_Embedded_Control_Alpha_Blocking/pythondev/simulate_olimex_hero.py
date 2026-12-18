"""Compare the compiled EXP-008 pipeline with nominal Olimex Rev B + HERO acquisition.

Model sources:
https://www.olimex.com/Products/Duino/Shields/SHIELD-EKG-EMG/
https://www.olimex.com/Products/Duino/Shields/SHIELD-EKG-EMG/resources/SHIELD-EKG-EMG-REV-B-SCHEMATIC.pdf
Already sampled EDF inputs cannot capture aliasing above 80 Hz, electrode noise,
actual board tolerances or internal amplifier saturation. No added noise by default.
"""
import argparse
import csv
import subprocess
from concurrent.futures import ThreadPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

from pipeline_helpers import BIN, DEFAULT_EDF, build, open_eeg
from tune_led_control import simulate

ROOT = DEFAULT_EDF.parents[1]
OUT = BIN / "olimex_hero"
FS = 160
BIAS = 1.5
PATHS = ("original", "afe", "adc")


def analog_filter(rate):
    # Two RC stages followed by a Bessel approximation to the 40 Hz Besselworth.
    hp = signal.butter(1, .16, "highpass", fs=rate, output="sos")
    lp = signal.bessel(3, 40, norm="mag", fs=rate, output="sos")
    return np.vstack([hp, hp, lp])


def acquire(x, gain, reference):
    # Interpolate the existing band-limited EEG for finer analog simulation.
    up = 8
    high = signal.resample_poly(x, up, 1, padtype="line", window=("kaiser", 9))
    sos = analog_filter(FS * up)
    y, _ = signal.sosfilt(sos, high, zi=signal.sosfilt_zi(sos) * high[0])
    voltage = BIAS + y[::up] * gain * 1e-6
    clipped = (voltage < 0) | (voltage > 3)
    voltage = np.clip(voltage, 0, 3)
    step = reference / 1024
    codes = np.clip(np.floor(voltage / step + .5), 0, 1023).astype(np.uint16)
    return (voltage - BIAS) * 1e6 / gain, (codes * step - BIAS) * 1e6 / gain, clipped


def pipeline(exe, x):
    payload = f"{FS} 8 13 0.5\n{len(x)}\n" + " ".join(map(str, x.astype(np.float32).tolist())) + "\n"
    result = subprocess.run([exe], input=payload, text=True, capture_output=True, check=True)
    values = np.fromstring(result.stdout, sep=" ").reshape(-1, 2)
    if len(values) != len(x) or not np.isfinite(values).all() or np.any(values[:, 1] < 0):
        raise ValueError("Invalid C++ results")
    return values.T


def rms(x):
    return np.sqrt(np.mean(x**2))


def evaluate(job):
    exe, path, args = job
    with open_eeg(path, "Oz") as (raw, ch):
        if raw.info["sfreq"] != FS:
            raise ValueError(f"Expected {FS} Hz in {path}")
        x = raw.get_data(picks=[ch], units="uV")[0]
    afe, adc, clipped = acquire(x, args.gain, args.reference)
    row = dict(subject=path.parent.name, run=path.stem[-3:], samples=len(x),
               clipped_samples=int(clipped.sum()), adc_error_uv=rms(adc-afe))
    traces = {}
    for name, values in zip(PATHS, (x, afe, adc)):
        filtered, power = pipeline(exe, values)
        # Fixed settings previously selected on this cohort, no re-tuning.
        led = simulate(FS, power, 199.5, .5, immediate=True)
        traces[name] = filtered, power, led
        row[name+"_power"] = power.mean()
        row[name+"_on"] = led.mean()
        row[name+"_disagreement"] = (led != traces["original"][2]).mean()
    row["adc_only_disagreement"] = (traces["adc"][2] != traces["afe"][2]).mean()
    row["adc_only_power_rmse"] = rms(traces["adc"][1] - traces["afe"][1])
    row["total_power_rmse"] = rms(traces["adc"][1] - traces["original"][1])
    return row, traces if path.parent.name == args.subject else None


def run(args):
    folders = sorted(ROOT.glob("S[0-9][0-9][0-9]"))
    if args.subject not in [p.name for p in folders]:
        raise ValueError("Select an existing subject such as S001")
    exe = build("power_runner", "BandpassFilter", "PowerEstimator")
    jobs = [(exe, p / f"{p.name}{r}.edf", args) for p in folders for r in ("R01", "R02")]
    OUT.mkdir(exist_ok=True)
    rows, example = [], {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row, traces in pool.map(evaluate, jobs):
            rows.append(row)
            if traces:
                example[row["run"]] = traces
            if len(rows) % 40 == 0:
                print(f"{len(rows)}/{len(jobs)} recordings", flush=True)
    with (OUT / "recordings.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return rows, example


def report(rows, example, args):
    def field(key):
        return np.array([float(row[key]) for row in rows]).reshape(-1, 2)

    n = len(rows)//2
    labels = ["R01 • Eyes open", "R02 • Eyes closed"]
    colors = ["#206896", "#ce5924"]
    config = f"Oz • {FS} Hz • {args.gain:g}× gain • {args.reference:g} V reference • 10 bits"
    lines = [config, f"{n} subjects, {len(rows)} runs, {int(field('samples').sum())} samples",
             "Fixed LED rule: 199.5 uV², 0.5 s ON, immediate OFF. Same cohort as tuning.",
             f"Clipped samples: {int(field('clipped_samples').sum())}",
             f"Mean ADC RMS error: {field('adc_error_uv').mean():.4f} uV"]
    for name in PATHS:
        on = field(name+"_on").mean(0)
        lines.append(f"{name}: R01 on {on[0]:.3%}, R02 on {on[1]:.3%}, "
                     f"balanced accuracy {(1-on[0]+on[1])/2:.3%}")
    for key in ("afe_disagreement", "adc_only_disagreement", "adc_disagreement"):
        lines.append(f"{key}: {field(key).mean():.4%}")
    base, afe, adc = [field(k+"_power") for k in PATHS]
    change = 100 * (adc/base - 1)
    for i, label in enumerate(labels):
        lines.append(f"{label}: median change {np.median(change[:, i]):+.2f}%, "
                     f"mean power {base[:,i].mean():.2f} -> {adc[:,i].mean():.2f} uV²")
    lines.append(f"Median ADC-only change: {np.median(100*(adc/afe-1)):+.4f}%")
    lines.append("Nominal model only. Existing EDF bandwidth, no added noise or component variation.")
    print("\n".join(lines))
    (OUT / "summary.txt").write_text("\n".join(lines), encoding="utf-8")

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    fig.suptitle(f"Simulated acquisition vs. original EEG   |   {n} subjects\n{config}", fontsize=15)
    ax, hist, delta, decisions = axes.flat
    limits = [min(base.min(), adc.min())*.8, max(base.max(), adc.max())*1.2]
    ax.loglog(limits, limits, "--", color="0.5", label="Equal power")
    for i, label in enumerate(labels):
        ax.scatter(base[:, i], adc[:, i], color=colors[i], alpha=.65, s=18, label=label)
        hist.hist(change[:, i], bins=np.linspace(change.min()-.01, change.max()+.01, 28),
                  color=colors[i], alpha=.65, label=label)
        delta.scatter(np.arange(1,n+1), 100*(adc[:,i]/afe[:,i]-1), s=16, alpha=.65, color=colors[i])
        decisions.bar(np.arange(2)+i*.36-.18, 100*np.array([field("adc_disagreement")[:,i].mean(),
                                                  field("adc_only_disagreement")[:,i].mean()]),
                      width=.36, color=colors[i], label=label)
    ax.set(title="Mean power per recording", xlabel="Original (µV²)", ylabel="Simulated (µV²)")
    ax.legend(fontsize=8)
    hist.set(title="Change after AFE and ADC", xlabel="Mean power change (%)", ylabel="Recordings")
    hist.legend(fontsize=8)
    delta.axhline(0, color="0.5", lw=.8)
    delta.set(title="Contribution of ADC quantization alone", xlabel="Subject number",
              ylabel="Change from AFE output (%)")
    decisions.set_xticks([0,1], ["Original vs. AFE + ADC", "AFE vs. AFE + ADC"])
    decisions.set(title="Time with different LED states", ylabel="Mean disagreement (%)")
    decisions.legend(fontsize=8)
    for container in decisions.containers:
        decisions.bar_label(container, fmt="%.3f%%", padding=3)
    decisions.margins(y=.25)
    fig.savefig(OUT / "cohort.png", dpi=135)
    plt.close(fig)

    fig, axes = plt.subplots(3, 2, figsize=(13, 7), sharex="col", layout="constrained",
                             gridspec_kw={"height_ratios":[3,2,1]})
    fig.suptitle(f"{args.subject}   |   {config}", fontsize=15)
    for i, run_id in enumerate(("R01", "R02")):
        traces = example[run_id]
        _, a, led_a = traces["original"]
        _, b, led_b = traces["adc"]
        time = np.arange(len(a))/FS
        ax, diff, state = axes[:,i]
        ax.set(title=labels[i], ylabel="Power (µV²)", xlim=(0,len(a)/FS))
        ax.plot(time, a, label="Original", color=colors[0])
        ax.plot(time, b, "--", label="AFE + ADC", color=colors[1])
        ax.axhline(199.5, color="0.4", lw=.9, ls=":", label="Threshold")
        ax.legend(fontsize=8, ncol=3)
        diff.plot(time, b-a, lw=.8, color="#74489c", label="Total change")
        diff.plot(time, b-traces["afe"][1], lw=.8, color="#00856c", label="ADC alone")
        diff.set_ylabel("Power difference (µV²)")
        diff.legend(fontsize=8, ncol=2)
        state.pcolormesh(np.arange(len(a)+1)/FS, [0,1,2], np.array([led_b,led_a], float),
                         cmap="Greens", vmin=0, vmax=1)
        state.set_yticks([.5,1.5], ["AFE + ADC","Original"])
        state.set_xlabel("Seconds   •   Green = LED on")
    fig.savefig(OUT / f"{args.subject}.png", dpi=135)
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", default="S001", help="Detailed plot only. Always process all subjects.")
    parser.add_argument("--gain", type=float, default=2848)
    parser.add_argument("--reference", type=float, choices=[3, 5], default=3)
    args = parser.parse_args()
    if not 205 <= args.gain <= 3596:
        parser.error("Set gain within the approximate shield range 205–3596")
    report(*run(args), args)
