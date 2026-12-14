"""Welch spectra on a fixed grid of complete, contiguous windows."""
import csv

import numpy as np
from scipy.signal import periodogram

from visualization import plot_psd


def spectra(raw, filtered, mask, fs, settings):
    size = round(settings["window_s"] * fs)
    step = size - round(settings["overlap"] * size)
    starts = np.arange(0, raw.shape[-1] - size + 1, step)
    indices = starts[:, None] + np.arange(size)
    keep = ~mask[indices].any(axis=1)
    if not keep.any():
        raise ValueError("No complete unflagged EEG windows")
    # Mean window periodograms implement Welch without joining disjoint segments.
    f, density = periodogram(np.stack([raw, filtered])[..., indices], fs,
                             window="hann", detrend="constant", scaling="density")
    estimates = {"raw": density[0].mean(axis=1),
                 "filtered": density[1].mean(axis=1),
                 "screened": density[1][:, keep].mean(axis=1)}
    return f, estimates, starts / fs, keep


def compare_psd(config, runs, signals, filtered, masks, picks, folder):
    labels = config["electrodes"] + ["Mean"]
    curves = {}
    peaks = []
    with (folder / "psd.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["variant", "run", "frequency_hz"] + [s + "_uV2_Hz" for s in labels])
        for run, info in runs.items():
            idx = picks[run]
            f, estimates, starts, keep = spectra(
                signals[run][idx], filtered[run][idx], masks[run],
                info["sampling_hz"], config["welch"])
            lo, hi = config["alpha_hz"]
            band = np.flatnonzero((f >= lo) & (f <= hi))
            for variant, psd in estimates.items():
                excluded = starts[~keep] if variant == "screened" else []
                count = len(starts) - len(excluded)
                values = np.vstack([psd, psd.mean(axis=0)])
                curves.setdefault(variant, {})[run] = (f, values, count)
                for hz, row in zip(f, values.T):
                    writer.writerow([variant, run, hz, *row])
                for label, row in zip(labels, values):
                    k = band[row[band].argmax()]
                    peaks.append([variant, run, label, count, " ".join(map(str, excluded)),
                                  f[k], row[k]])
    with (folder / "psd_peaks.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["variant", "run", "channel", "windows", "excluded_starts_s",
                         "max_bin_hz", "density_uV2_Hz"])
        writer.writerows(peaks)
    plot_psd(config, curves, folder / "figures")
    return curves
