"""Compare unfiltered baseline voltages at matched times and at extrema."""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import MultipleLocator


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
