"""Stream an EDF channel through BandpassFilter and PowerEstimator and compare with SciPy."""
import argparse
from pathlib import Path
import subprocess

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import butter, lfilter, sosfilt

from pipeline_helpers import BIN, DEFAULT_EDF, build, open_eeg


def estimate_power(filtered, rate, tau):
    """Exponentially weighted mean square in µV², starting from zero power."""
    alpha = -np.expm1(-1.0 / (rate * tau))
    return lfilter([alpha], [1, alpha - 1], np.square(filtered, dtype=np.float64))


def stream(exe, raw, channel, rate, band, tau):
    # Store the traces for plotting, but send only one small block at a time.
    traces = np.empty((raw.n_times, 3))
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as proc:
        proc.stdin.write(f"{rate} {band[0]} {band[1]} {tau}\n")
        for start in range(0, raw.n_times, 64):
            stop = min(start + 64, raw.n_times)
            samples = raw.get_data(picks=[channel], start=start, stop=stop, units="uV")[0]
            block = traces[start:stop]
            block[:, 0] = samples.astype(np.float32)
            proc.stdin.write(f"{len(block)}\n" + " ".join(map(str, block[:, 0])) + "\n")
            proc.stdin.flush()
            for row in block:
                filtered, power = proc.stdout.readline().split()
                row[1:] = float(filtered), float(power)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("C++ power runner failed")
    if not np.isfinite(traces).all() or (traces[:, 2] < 0).any():
        raise ValueError("Nonfinite signal or negative power")
    return traces.T


def compare(label, actual, expected, unit):
    error = actual - expected
    rms = np.sqrt(np.mean(error**2))
    limit = 1e-4 * np.sqrt(np.mean(expected**2))
    print(f"{label}: RMS error {rms:.6g} {unit}, limit {limit:.6g} {unit}")
    return rms <= limit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edf", type=Path, default=DEFAULT_EDF)
    parser.add_argument("--channel", default="Oz")
    parser.add_argument("--band", type=float, nargs=2, default=(8, 13), metavar=("LOW", "HIGH"))
    parser.add_argument("--tau", type=float, default=0.5, help="Time constant in seconds (default 0.5)")
    parser.add_argument("--no-show", action="store_true")
    args = parser.parse_args()
    low, high = args.band
    with open_eeg(args.edf, args.channel) as (raw, channel):
        rate = raw.info["sfreq"]
        if not 0 < low < high < rate / 2:
            parser.error(f"Require 0 < LOW < HIGH < {rate / 2:g} Hz")
        if not np.isfinite(args.tau) or args.tau <= 0:
            parser.error("--tau must be finite and positive")
        exe = build("power_runner", "BandpassFilter", "PowerEstimator")
        x, filtered, power = stream(exe, raw, channel, rate, args.band, args.tau)

    sos = butter(1, args.band, btype="bandpass", fs=rate, output="sos")
    reference = sosfilt(sos, x)
    expected = estimate_power(reference, rate, args.tau)
    isolated = estimate_power(filtered, rate, args.tau)
    print(f"{args.edf.stem} / {channel} / {len(x)} samples at {rate:g} Hz")
    passed = all([
        compare("Bandpass", filtered, reference, "uV"),
        compare("Estimator alone", power, isolated, "uV^2"),
        compare("Full pipeline", power, expected, "uV^2"),
    ])
    print(f"Mean power: C++ {power.mean():.6g}, SciPy {expected.mean():.6g} uV^2")

    t = np.arange(len(x)) / rate
    fig, (wave, estimate, residual) = plt.subplots(3, 1, figsize=(12, 8), layout="constrained")
    fig.suptitle(f"{args.edf.stem} / {args.channel}    |    {low:g}–{high:g} Hz    |    τ = {args.tau:g} s")
    wave.plot(t, x, color="0.7", label="EEG")
    wave.plot(t, filtered, label="C++ bandpass")
    wave.set(xlim=(0, min(2, t[-1])), ylabel="Signal (µV)", xlabel="Time (s)")
    wave.legend(ncol=2)
    estimate.plot(t, power, label="C++")
    estimate.plot(t, expected, "--", label="SciPy")
    estimate.set(ylabel="Power (µV²)", xlim=(0, t[-1]))
    estimate.legend()
    residual.plot(t, power - expected, color="teal")
    residual.set(xlabel="Time (s)", ylabel="C++ − SciPy (µV²)", xlim=(0, t[-1]))
    path = BIN / f"power_{args.edf.stem}_{channel.rstrip('.')}.png"
    fig.savefig(path, dpi=150)
    print(path)
    print("PASS" if passed else "FAIL")
    if not args.no_show:
        plt.show()
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
