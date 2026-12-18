"""Build and test the host version of BandpassFilter. Run with --help for options."""
import argparse
from pathlib import Path
import subprocess

import matplotlib.pyplot as plt
import numpy as np

from pipeline_helpers import BIN, DEFAULT_EDF, build, open_eeg

TONES = (1, 10, 18)


def run_filter(samples, rate, band):
    data = f"{rate} {band[0]} {band[1]}\n" + "\n".join(map(str, samples.tolist()))
    result = subprocess.run([build("bandpass_runner", "BandpassFilter")], input=data, text=True, stdout=subprocess.PIPE, check=True)
    output = np.fromstring(result.stdout, sep=" ")
    if output.shape != samples.shape or not np.isfinite(output).all():
        raise ValueError("Expected one finite C++ output per input sample")
    return output


def spectrum(x, rate):
    window = np.hanning(len(x))
    return np.fft.rfftfreq(len(x), 1 / rate), 2 * abs(np.fft.rfft(x * window)) / window.sum()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["synthetic", "dataset"])
    parser.add_argument("--edf", type=Path, default=DEFAULT_EDF)
    parser.add_argument("--channel", default="Oz")
    parser.add_argument("--band", type=float, nargs=2, default=(8, 13), metavar=("LOW", "HIGH"))
    parser.add_argument("--no-show", action="store_true", help="Save the plot without opening a window")
    args = parser.parse_args()
    dataset = args.mode == "dataset"
    if dataset:
        with open_eeg(args.edf, args.channel) as (raw, channel):
            x = raw.get_data(picks=[channel], units="uV")[0]
            rate = raw.info["sfreq"]
        label, unit = f"{args.edf.stem} / {args.channel}", "µV"
    else:
        rate = 160
        t = np.arange(10 * rate) / rate
        x = sum(np.sin(2 * np.pi * f * t) for f in TONES)
        label, unit = "Synthetic / 1 + 10 + 18 Hz", "Amplitude"

    low, high = args.band
    if not 0 < low < high < rate / 2:
        parser.error(f"Require 0 < LOW < HIGH < {rate / 2:g} Hz")
    x = x.astype(np.float32)
    y = run_filter(x, rate, args.band)
    t = np.arange(len(x)) / rate
    fig, (wave, detail, freq) = plt.subplots(3, 1, figsize=(11, 8), layout="constrained")
    fig.suptitle(f"{label}    |    {low:g}–{high:g} Hz bandpass    |    {rate:g} samples/s")
    wave.plot(t, x, color="0.68", label="Input")
    wave.plot(t, y, label="C++")
    wave.set(xlim=(0, min(2, t[-1])), ylabel=unit, xlabel="Time (s)")
    wave.legend(loc="upper right")
    passed = True
    if dataset:
        from scipy.signal import butter, sosfilt

        # One prototype pole gives a two-pole bandpass. Match step()'s zero initial state.
        sos = butter(1, args.band, btype="bandpass", fs=rate, output="sos")
        reference = sosfilt(sos, x)
        wave.plot(t, reference, "--", color="darkorange", label="SciPy")
        wave.legend(loc="upper right", ncol=3)
        error = y - reference
        rms = np.sqrt(np.mean(error**2))
        limit = 1e-4 * np.sqrt(np.mean(reference**2))
        passed = rms <= limit
        print(f"RMS error {rms:.6g} uV (limit {limit:.6g}), peak error {max(abs(error)):.6g} uV")
        detail.plot(t, error, lw=0.7, color="teal")
        detail.set(xlabel="Time (s)", ylabel="C++ − SciPy (µV)", xlim=(0, t[-1]))
    else:
        # Measure whole cycles after allowing two seconds for startup transients.
        steady = y[2 * rate:]
        gains = 2 * abs(np.fft.rfft(steady)[np.array(TONES) * 8]) / len(steady)
        detail.bar([f"{f} Hz" for f in TONES], gains, color="teal")
        detail.axhline(1, color="0.5", ls="--")
        detail.set(ylabel="Output / input amplitude", ylim=(0, 1.15))
        for i, (f, gain) in enumerate(zip(TONES, gains)):
            print(f"{f} Hz gain {gain:.4f}")
            detail.text(i, gain + .025, f"{gain:.3f}", ha="center")
            passed &= (gain >= 2**-0.5 - .001 if low <= f <= high else gain <= 2**-0.5 + .001)

    freq.axvspan(low, high, color="teal", alpha=.12, label="Passband")
    freq.plot(*spectrum(x, rate), color="0.6", label="Input")
    freq.plot(*spectrum(y, rate), label="C++")
    freq.set(xlabel="Frequency (Hz)", ylabel=unit, xlim=(0, min(rate / 2, max(30, high + 5))))
    freq.legend()
    path = BIN / f"bandpass_{args.mode}.png"
    fig.savefig(path, dpi=150)
    print(path)
    print("PASS" if passed else "FAIL")
    if not args.no_show:
        plt.show()
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
