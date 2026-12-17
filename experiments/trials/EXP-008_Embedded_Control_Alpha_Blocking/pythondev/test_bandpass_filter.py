"""Build and test the host version of BandpassFilter. Run with --help for options."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

import matplotlib.pyplot as plt
import numpy as np

EXP = Path(__file__).resolve().parents[1]
BIN = EXP / "bin"
DEFAULT_EDF = EXP.parents[2] / "eegdata/S001/S001R02.edf"
TONES = (1, 10, 18)


def build():
    BIN.mkdir(exist_ok=True)
    sources = ["../algorithm/src/BandpassFilter.cpp", "../pythondev/bandpass_runner.cpp"]
    exe = BIN / ("bandpass_runner.exe" if os.name == "nt" else "bandpass_runner")
    compiler = shutil.which("g++") or shutil.which("clang++")
    if compiler:
        command = [compiler, "-std=c++11", "-O2", "-I../algorithm/header", *sources, "-o", exe]
    else:
        command = ["cl", "/nologo", "/EHsc", "/O2", "/I../algorithm/header", *sources,
                   "/Fe:bandpass_runner.exe"]
        if not shutil.which("cl"):
            locator = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Visual Studio/Installer/vswhere.exe"
            if not locator.exists():
                raise SystemExit("Install a C++ compiler (MSVC, g++ or clang++).")
            root = subprocess.check_output(
                [locator, "-latest", "-products", "*", "-requires",
                 "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
                text=True).strip()
            setup = Path(root) / "VC/Auxiliary/Build/vcvars64.bat"
            if not setup.exists():
                raise SystemExit("Install Visual Studio Desktop development with C++.")
            # Keep the compiler environment local to this build.
            batch = BIN / "build_bandpass.cmd"
            batch.write_text(f'@echo off\ncall "{setup}" >nul || exit /b 1\n' + " ".join(command) + "\n")
            command = ["cmd.exe", "/d", "/c", batch.name]
    subprocess.run(command, cwd=BIN, check=True)
    return exe


def run_filter(samples, rate, band):
    data = f"{rate} {band[0]} {band[1]}\n" + "\n".join(map(str, samples.tolist()))
    result = subprocess.run([build()], input=data, text=True, stdout=subprocess.PIPE, check=True)
    output = np.fromstring(result.stdout, sep=" ")
    if output.shape != samples.shape or not np.isfinite(output).all():
        raise ValueError("Expected one finite C++ output per input sample")
    return output


def load_eeg(path, channel):
    import mne

    with mne.io.read_raw_edf(path, verbose=False) as raw:
        names = {name.rstrip(".").lower(): name for name in raw.ch_names}
        key = channel.rstrip(".").lower()
        if key not in names:
            raise SystemExit(f"Unknown channel {channel}. Available: {', '.join(raw.ch_names)}")
        return raw.get_data(picks=[names[key]], units="uV")[0], raw.info["sfreq"]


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
        x, rate = load_eeg(args.edf, args.channel)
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
