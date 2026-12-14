"""Whole-scalp Phase 5 estimates and template-based sensor maps."""
import csv

import mne
import numpy as np
from matplotlib.figure import Figure
from scipy.signal import welch
from scipy.stats import rankdata

from alpha_power import band_power


def analyze_scalp(config, runs, filtered, folder):
    montage = mne.channels.make_standard_montage("colin27_1005")
    canonical = {name.upper(): name for name in montage.ch_names}
    channels = runs["R01"]["channels"]
    names = [canonical[ch] for ch in channels]
    if len(set(names)) != 64:
        raise ValueError("Expected 64 unique template electrodes")
    info = mne.create_info(names, runs["R01"]["sampling_hz"], "eeg")
    info.set_montage(montage)
    alpha, relative = {}, {}
    for run, data in filtered.items():
        if runs[run]["channels"] != channels:
            raise ValueError("Mismatched channel order")
        fs = runs[run]["sampling_hz"]
        size = round(fs * config["welch"]["window_s"])
        f, psd = welch(data, fs, window="hann", nperseg=size,
                       noverlap=round(size * config["welch"]["overlap"]))
        alpha[run] = band_power(f, psd, config["alpha_hz"])
        broad = band_power(f, psd, config["bandpass_hz"])
        if not np.all(np.isfinite(broad) & (broad >= alpha[run]) & (alpha[run] > 0)):
            raise ValueError(f"Invalid power in {run}")
        relative[run] = 100 * alpha[run] / broad

    opened, closed = alpha["R01"], alpha["R02"]
    difference = closed - opened
    blocking = 100 * difference / closed
    with (folder / "electrode_power.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["blocking_rank", "channel", "open_uV2", "closed_uV2",
                         "delta_uV2", "blocking_pct", "open_relative_pct",
                         "closed_relative_pct", "delta_rank", "closed_rank"])
        columns = [rankdata(-blocking, method="min"), names, opened, closed,
                   difference, blocking, relative["R01"], relative["R02"],
                   rankdata(-difference, method="min"), rankdata(-closed, method="min")]
        for i in np.argsort(-blocking):
            writer.writerow([int(col[i]) if j in (0, 8, 9) else col[i]
                             for j, col in enumerate(columns)])
    plot_maps(info, config["subject"], folder / "figures", [
        ("13_absolute", "Alpha power (µV²)", opened, closed),
        ("14_change", "Change between runs", difference, blocking),
        ("15_relative", "Alpha share of 1–40 Hz power (%)", relative["R01"], relative["R02"]),
    ])


def plot_maps(info, subject, folder, pairs):
    for filename, title, left, right in pairs:
        fig = Figure(figsize=(10, 4.7), layout="constrained")
        axes = fig.subplots(1, 2)
        change = filename == "14_change"
        titles = ("Closed − open (µV²)", "Blocking (%)") if change else ("R01   Eyes open", "R02   Eyes closed")
        for ax, data, heading in zip(axes, [left, right], titles):
            low = min(0, data.min()) if change else 0
            high = data.max() if change else max(left.max(), right.max())
            if low < 0:
                high = max(abs(low), high)
                low = -high
            im, _ = mne.viz.plot_topomap(
                data, info, axes=ax, show=False, contours=0, res=160,
                image_interp="linear", extrapolate="head", sensors="k.",
                sphere=(0, 0, 0, .11),
                names=[ch if ch in ("O1", "Oz", "O2", "PO8", "PO7", "P8", "Pz", "Cz", "Fz")
                       else "" for ch in info.ch_names],
                cmap="RdBu_r" if low < 0 else "viridis", vlim=(low, high))
            for label in ax.texts:
                if label.get_text():
                    label.set_fontsize(8)
                    label.set_bbox(dict(facecolor="white", edgecolor="none", alpha=.88, pad=1))
            ax.set_title(heading)
            fig.colorbar(im, ax=ax, shrink=.76)
        fig.suptitle(f"{subject}    /    {title}", weight="bold")
        fig.supxlabel("Nose up   ·   Left hemisphere on left   ·   Template electrode positions", fontsize=10)
        fig.savefig(folder / f"{filename}.png", dpi=115)
