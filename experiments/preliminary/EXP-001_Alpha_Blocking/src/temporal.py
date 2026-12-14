"""Descriptive temporal comparisons using the Phase 5 power definitions."""
import csv

import numpy as np
from scipy.signal import periodogram

from alpha_power import band_power
from visualization import plot_temporal


def window_features(data, mask, fs, duration, config):
    size = round(duration * fs)
    hop = size - round(config["welch"]["overlap"] * size)
    start = np.arange(0, data.shape[1] - size + 1, hop)
    if not start.size:
        raise ValueError("Window exceeds baseline duration")
    idx = start[:, None] + np.arange(size)
    f, density = periodogram(data[:, idx], fs=fs, window="hann",
                             detrend="constant", scaling="density")
    # Integration and averaging commute. Average spectra, not voltage traces.
    mean_psd = density.mean(axis=0)
    alpha = band_power(f, mean_psd, config["alpha_hz"])
    broad = band_power(f, mean_psd, config["bandpass_hz"])
    if np.any(broad <= 0) or not np.isfinite(broad).all():
        raise ValueError("Invalid broadband power")
    return start / fs, mask[idx].any(axis=1), alpha, 100 * alpha / broad


def analyze_temporal(config, runs, filtered, masks, picks, folder):
    series = {}
    windows, stats, overlap = [], [], []
    for duration in config["temporal_windows_s"]:
        series[duration] = {}
        for run, info in runs.items():
            features = window_features(filtered[run][picks[run]], masks[run],
                                       info["sampling_hz"], duration, config)
            series[duration][run] = features
            starts, flagged, alpha, relative = features
            for row in zip(starts, starts + duration, flagged, alpha, relative):
                windows.append([duration, run, *row])
        for variant in ("filtered", "screened"):
            for index, metric in enumerate(("alpha_uV2", "relative_pct"), start=2):
                values = {}
                for run, features in series[duration].items():
                    x = features[index]
                    if variant == "screened":
                        x = x[~features[1]]
                    if not x.size:
                        raise ValueError(f"No retained windows for {run}")
                    values[run] = x
                    stats.append([duration, variant, metric, run, len(x), x.mean(),
                                  np.median(x), x.std(), 100*x.std()/x.mean(),
                                  x.min(), x.max()])
                opened, closed = values["R01"], values["R02"]
                # All cross-run pairs, without assuming matching elapsed times.
                differences = closed[:, None] - opened
                overlap.append([duration, variant, metric, opened.max(), closed.min(),
                                closed.min() - opened.max(), differences.size,
                                int((differences <= 0).sum()), 100*(differences > 0).mean()])
    # Shift the reference grid by half a hop to check Hann weighting of bursts.
    alignment = []
    duration = config["welch"]["window_s"]
    for run, info in runs.items():
        fs = info["sampling_hz"]
        offset = round(duration * fs * (1 - config["welch"]["overlap"]) / 2)
        t, flags, alpha, relative = window_features(
            filtered[run][picks[run], offset:], masks[run][offset:], fs, duration, config)
        for row in zip(t + offset/fs, t + offset/fs + duration, flags, alpha, relative):
            alignment.append([duration, run, *row])
    for name, header, rows in [
        ("temporal_shifted", "seconds run start_s end_s flagged alpha_uV2 relative_pct", alignment),
        ("alpha_power_windows", "seconds run start_s end_s flagged alpha_uV2 relative_pct", windows),
        ("temporal_summary", "seconds variant metric run n mean median sd cv_pct min max", stats),
        ("temporal_overlap", "seconds variant metric open_max closed_min gap pairs closed_le_open closed_gt_open_pct", overlap),
    ]:
        with (folder / f"{name}.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header.split())
            writer.writerows(rows)
    plot_temporal(series, folder / "figures")
