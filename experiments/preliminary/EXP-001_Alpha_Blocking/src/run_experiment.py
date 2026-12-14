"""Inspect baseline recordings without modifying or filtering them."""

import hashlib
import json
from pathlib import Path
import platform

import mne
import numpy as np
from visualization import plot_baselines, plot_review
from preprocessing import preprocess
from spectral_analysis import compare_psd
from alpha_power import compare_alpha
from temporal import analyze_temporal
from topography import analyze_scalp
from report import build_report

EXPERIMENT = Path(__file__).resolve().parents[1]
DATA = EXPERIMENT.parents[2] / "eegdata"


def inspect_run(path, expected, electrodes):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f"Checksum mismatch for {path.name}")

    raw = mne.io.read_raw_edf(path, preload=True, verbose="WARNING")
    raw.rename_channels(lambda name: name.rstrip(".").upper())
    names = raw.ch_names
    values = raw.get_data(units="uV")
    if not np.isfinite(values).all():
        raise ValueError(f"Nonfinite values in {path.name}")

    active = np.flatnonzero(np.any(values != 0, axis=0))
    end = int(active[-1]) + 1 if active.size else 0
    ranges = {}
    for electrode in electrodes:
        signal = values[names.index(electrode.upper())]
        ranges[electrode] = [float(signal.min()), float(signal.max())]

    montage = mne.channels.make_standard_montage("colin27_1005")
    standard = {name.upper() for name in montage.ch_names}
    summary = {
        "sha256": digest,
        "sampling_hz": raw.info["sfreq"],
        "samples_per_channel": int(raw.n_times),
        "duration_s": raw.n_times / raw.info["sfreq"],
        "trailing_zero_samples_per_channel": int(raw.n_times) - end,
        "channels": names,
        "all_finite": True,
        "flat_channels": [names[i] for i in np.flatnonzero(np.ptp(values, axis=1) == 0)],
        "range_uV": ranges,
        "embedded_montage": raw.get_montage() is not None,
        "unmatched_colin27_1005": sorted(set(names) - standard),
        "annotations": [
            dict(label=str(a["description"]), onset_s=float(a["onset"]),
                 duration_s=float(a["duration"])) for a in raw.annotations
        ],
    }
    return summary, values[:, :end]


def main():
    config = json.loads((EXPERIMENT / "config/experiment.json").read_text())
    subject = config["subject"]
    checksums = {}
    for line in (DATA / "SHA256SUMS.txt").read_text().splitlines():
        digest, filename = line.split(maxsplit=1)
        checksums[filename.lstrip("*./")] = digest

    runs = {}
    signals = {}
    for run, condition in config["runs"].items():
        filename = f"{subject}/{subject}{run}.edf"
        runs[run], signals[run] = inspect_run(
            DATA / filename, checksums[filename], config["electrodes"])
        runs[run]["condition"] = condition
    report = dict(config=config, python=platform.python_version(), mne=mne.__version__,
                  numpy=np.__version__, recordings=runs)
    output = EXPERIMENT / "results/inspection.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(output)
    picks = {run: [info["channels"].index(e.upper()) for e in config["electrodes"]]
             for run, info in runs.items()}
    figures = output.parent / "figures"
    plot_review(config, runs, signals, figures)
    plot_baselines(config, runs, {r: x[picks[r]] for r, x in signals.items()}, figures)
    filtered, masks = preprocess(config, runs, signals, picks, EXPERIMENT)
    curves = compare_psd(config, runs, signals, filtered, masks, picks, output.parent)
    compare_alpha(config, curves, output.parent)
    analyze_temporal(config, runs, filtered, masks, picks, output.parent)
    analyze_scalp(config, runs, filtered, output.parent)
    build_report(output.parent)


if __name__ == "__main__":
    main()

