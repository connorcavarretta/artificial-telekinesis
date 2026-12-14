"""Compare unfiltered baseline voltages at matched times and at extrema."""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import MultipleLocator


def plot_review(config, runs, signals, folder):
    folder.mkdir(exist_ok=True)
    labels = ["Fpz", "Fz", "Cz", "Pz", "POz", "O1", "Oz", "O2"]
    windows = [(r, a, b) for r, pairs in config["review_s"].items() for a, b in pairs]
    fig = Figure(figsize=(12, 8), layout="constrained")
    axes = fig.subplots(len(labels), len(windows), sharex="col", sharey=True)
    for col, (run, a, b) in enumerate(windows):
        fs = runs[run]["sampling_hz"]
        idx = np.arange(round(a * fs), round(b * fs))
        axes[0, col].set_title(f"{run}   /   {a}–{b} s")
        for row, label in enumerate(labels):
            ax = axes[row, col]
            ch = runs[run]["channels"].index(label.upper())
            ax.plot(idx / fs, signals[run][ch, idx], lw=1,
                    color="#16598e" if run == "R01" else "#ab4813")
            ax.set_xlim(a, b)
            ax.grid(alpha=.25)
            if col == 0:
                ax.set_ylabel(label, rotation=0, labelpad=22)
    fig.suptitle("Raw EEG   /   µV on a common scale", weight="bold")
    fig.supxlabel("Seconds from run start")
    fig.savefig(folder / "05_regional_review.png", dpi=100)


def plot_baselines(config, runs, signals, folder):
    folder.mkdir(exist_ok=True)
    views = [
        ("01_baseline", "Full baseline", None, 10),
        ("02_five_seconds", "Middle five seconds", 5, 0.5),
        ("03_one_second", "Middle second", 1, 0.1),
        ("04_extremes", "Largest absolute voltage per trace", 2, 0.5),
    ]
    for filename, title, seconds, tick in views:
        extremes = filename == "04_extremes"
        fig = Figure(figsize=(12, 6), layout="constrained")
        axes = fig.subplots(3, 2, sharey=True)
        fig.suptitle(f"{config['subject']}   /   {title}", fontsize=16, weight="bold")
        for col, (run, data) in enumerate(signals.items()):
            fs = runs[run]["sampling_hz"]
            n = data.shape[1]
            size = round(seconds * fs) if seconds else n
            color = ["#16598e", "#ab4813"][col]
            axes[0, col].set_title(f"{run}   ·   {runs[run]['condition']}", color=color)
            for row, (name, trace) in enumerate(zip(config["electrodes"], data)):
                ax = axes[row, col]
                peak = int(np.argmax(abs(trace)))
                center = peak if extremes else n // 2
                start = max(0, min(center - size // 2, n - size))
                idx = np.arange(start, start + size)
                ax.plot(idx / fs, trace[idx], color=color, lw=0.65 if not seconds else 1.1)
                ax.set_xlim(start / fs, (start + size) / fs)
                ax.xaxis.set_major_locator(MultipleLocator(tick))
                ax.grid(color="#dfe5eb", linewidth=0.7)
                ax.spines[["top", "right"]].set_visible(False)
                if col == 0:
                    ax.set_ylabel(f"{name} (µV)", weight="bold")
                if extremes:
                    ax.scatter(peak/fs, trace[peak], color="#98144a", zorder=3)
                    ax.text(.02, .9, f"{trace[peak]:.0f} µV at {peak/fs:.3f} s",
                            transform=ax.transAxes, va="top", backgroundcolor="white")
        fig.supxlabel("Seconds from run start" + ("   ·   Independent windows" if extremes else ""))
        fig.savefig(folder / f"{filename}.png", dpi=150)
        fig.clear()


def plot_filtered(config, runs, signals, filtered, picks, folder):
    fig = Figure(figsize=(12, 7), layout="constrained")
    axes = fig.subplots(3, 4, sharex="col", sharey=True)
    windows = [(r, a, b) for r, pairs in config["review_s"].items() for a, b in pairs]
    for col, (run, a, b) in enumerate(windows):
        fs = runs[run]["sampling_hz"]
        idx = np.arange(round(a * fs), round(b * fs))
        axes[0, col].set_title(f"{run}   /   {a}–{b} s")
        for row, ch in enumerate(picks[run]):
            ax = axes[row, col]
            ax.plot(idx/fs, signals[run][ch, idx], color="#969ba6", lw=1.6)
            ax.plot(idx/fs, filtered[run][ch, idx], lw=1.2,
                    color="#16598e" if run == "R01" else "#ab4813")
            ax.set_xlim(a, b)
            ax.grid(alpha=.2)
            if col == 0:
                ax.set_ylabel(config["electrodes"][row] + " (µV)")
    fig.suptitle("Raw (gray) and bandpass filtered (color)   /   occipital EEG", weight="bold")
    fig.supxlabel("Seconds from run start")
    fig.savefig(folder / "06_filter_comparison.png", dpi=100)


def plot_psd(config, curves, folder):
    titles = {"raw": "Raw baseline", "filtered": "Bandpass filtered",
              "screened": "Filtered with flagged windows omitted"}
    lo, hi = config["alpha_hz"]
    zoom = (lo - 2, hi + 2)
    upper = max(y[:, (f >= zoom[0]) & (f <= zoom[1])].max()
                for group in curves.values() for f, y, _ in group.values())
    for num, (variant, group) in enumerate(curves.items(), 7):
        fig = Figure(figsize=(11, 6), layout="constrained")
        grid = fig.add_gridspec(2, 6, height_ratios=[1.3, 1])
        axes = [fig.add_subplot(grid[0, :3]), fig.add_subplot(grid[0, 3:])]
        axes.extend(fig.add_subplot(grid[1, i:i+2]) for i in (0, 2, 4))
        fig.suptitle(f"{config['subject']}    /    {titles[variant]}", weight="bold")
        for ax, name, ch in zip(axes, ["Mean · log scale", "Mean · linear scale",
                                       *config["electrodes"]], [-1, -1, 0, 1, 2]):
            ax.axvspan(lo, hi, color="#e2eee5")
            for run, (f, y, count) in group.items():
                ax.plot(f, y[ch], color="#16598e" if run == "R01" else "#ab4813",
                        lw=1.6, label=f"{config['runs'][run]} ({count} windows)")
            ax.set_title(name, fontsize=11)
            ax.grid(alpha=.2)
            if ax is axes[0]:
                ax.set_yscale("log")
                ax.set(xlim=(0, 45), ylim=(.01, 10000))
                ax.legend(fontsize=9, loc="upper right")
            else:
                ax.set(xlim=zoom, ylim=(0, upper * 1.08))
                ax.xaxis.set_major_locator(MultipleLocator(1))
        fig.supxlabel("Frequency (Hz)    /    shaded region = alpha", fontsize=11)
        fig.supylabel("Power spectral density (µV²/Hz)", fontsize=11)
        fig.savefig(folder / f"{num:02d}_psd_{variant}.png", dpi=105)


def plot_alpha(config, filtered, powers, labels, folder):
    fig = Figure(figsize=(11, 5), layout="constrained")
    spectrum, bars = fig.subplots(1, 2)
    lo, hi = config["alpha_hz"]
    positions = np.arange(len(labels))
    for run, color, offset in [("R01", "#16598e", -.2), ("R02", "#ab4813", .2)]:
        f, psd, _ = filtered[run]
        band = (f >= lo) & (f <= hi)
        spectrum.plot(f, psd[-1], color=color, label=config["runs"][run])
        spectrum.fill_between(f, psd[-1], where=band, color=color, alpha=.35)
        values = powers["filtered"][run]
        rects = bars.bar(positions + offset, values, .38, color=color)
        bars.bar_label(rects, fmt="%.1f", padding=3, fontsize=9)
    spectrum.set(xlim=(lo-2, hi+2), ylim=(0, None), xlabel="Frequency (Hz)",
                 ylabel="Mean PSD (µV²/Hz)", title="Shaded area within the alpha band")
    spectrum.legend()
    bars.set_xticks(positions, labels)
    bars.set(ylabel="Alpha power (µV²)", title="Integrated power by electrode")
    bars.margins(y=.13)
    for ax in (spectrum, bars):
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=.2)
    fig.suptitle(f"{config['subject']}    /    Filtered EEG    /    {lo}–{hi} Hz", weight="bold")
    fig.savefig(folder / "10_alpha_power.png", dpi=110)


def plot_temporal(series, folder):
    for timeline, filename in [(True, "11_alpha_time"), (False, "12_alpha_distribution")]:
        fig = Figure(figsize=(11, 7), layout="constrained")
        axes = fig.subplots(len(series), 2, sharex="col", sharey="col", squeeze=False)
        for row, (seconds, runs) in enumerate(series.items()):
            axes[row, 0].set_ylabel(f"{seconds:g} s", rotation=0, labelpad=21, weight="bold")
            for col, ax in enumerate(axes[row]):
                for run, color in [("R01", "#16598e"), ("R02", "#ab4813")]:
                    start, flag, absolute, relative = runs[run]
                    x = (absolute, relative)[col]
                    if timeline:
                        t = start + seconds/2
                        ax.plot(t, x, color=color, lw=1, marker=".", ms=3)
                        ax.scatter(t[flag], x[flag], facecolors="none", edgecolors="#962060",
                                   s=30, zorder=4)
                    else:
                        for subset, style in [(x, "-"), (x[~flag], "--")]:
                            if style == "--" and not flag.any():
                                continue
                            ax.ecdf(subset, color=color, ls=style, lw=1.6)
                ax.grid(alpha=.22)
                ax.spines[["top", "right"]].set_visible(False)
                if not timeline:
                    ax.set_yticks([0, .5, 1], ["0%", "50%", "100%"])
        for col in range(2):
            limit = max(features[2 + col].max() for runs in series.values()
                        for features in runs.values()) * 1.05
            if timeline:
                axes[0, col].set_ylim(0, limit)
            else:
                axes[0, col].set_xlim(0, limit)
                axes[0, col].set_ylim(-.03, 1.03)
        axes[0, 0].set_title("Occipital alpha power (µV²)")
        axes[0, 1].set_title("Alpha share of 1–40 Hz power (%)")
        key = "Rings mark flagged windows" if timeline else "Dashed blue excludes flagged windows"
        fig.suptitle(f"Blue = eyes open    /    Orange = eyes closed    /    {key}", fontsize=12)
        fig.supxlabel("Window midpoint in each run (s)" if timeline else
                      "Fraction of windows at or below each value on the horizontal axis", fontsize=11)
        fig.savefig(folder / f"{filename}.png", dpi=100)
