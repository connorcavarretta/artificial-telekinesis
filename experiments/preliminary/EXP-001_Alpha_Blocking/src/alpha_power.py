"""Integrate Phase 4 linear PSDs and compare the two baselines."""
import csv

import numpy as np
from scipy.integrate import trapezoid

from visualization import plot_alpha


def band_power(f, density, bounds):
    lo, hi = bounds
    if not f[0] <= lo < hi <= f[-1]:
        raise ValueError("Band outside PSD frequency range")
    # Include interpolated endpoints if the Welch grid changes.
    grid = np.r_[lo, f[(f > lo) & (f < hi)], hi]
    return np.array([trapezoid(np.interp(grid, f, row), grid) for row in density])


def compare_alpha(config, curves, folder):
    labels = config["electrodes"] + ["Mean"]
    rows = []
    powers = {}
    for variant, runs in curves.items():
        absolute = {}
        relative = {}
        for run, (f, psd, _) in runs.items():
            # Last PSD row is the mean. Compute means after channel integration.
            alpha = band_power(f, psd[:-1], config["alpha_hz"])
            broad = band_power(f, psd[:-1], config["bandpass_hz"])
            if np.any(alpha <= 0) or np.any(broad <= 0):
                raise ValueError(f"Nonpositive power for {variant} {run}")
            absolute[run] = np.r_[alpha, alpha.mean()]
            relative[run] = 100 * absolute[run] / np.r_[broad, broad.mean()]
        powers[variant] = absolute
        opened, closed = absolute["R01"], absolute["R02"]
        delta = closed - opened
        rows.extend(zip([variant] * len(labels), labels, opened, closed, delta,
                        closed / opened, 100 * delta / opened, 100 * delta / closed,
                        relative["R01"], relative["R02"]))
    with (folder / "alpha_power.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["variant", "channel", "open_uV2", "closed_uV2", "delta_uV2",
                         "closed_over_open", "increase_pct", "blocking_pct",
                         "open_relative_pct", "closed_relative_pct"])
        writer.writerows(rows)
    plot_alpha(config, curves["filtered"], powers, labels, folder / "figures")
