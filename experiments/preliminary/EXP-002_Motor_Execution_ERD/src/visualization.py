"""Review complete epochs without filtering, averaging or baseline correction."""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Patch

COLORS = {"T0": "#d2dbe4", "T1": "#00796f", "T2": "#bc501c"}


def plot_review(cfg, recordings, names, folder):
    fs = cfg["sampling_hz"]
    channels = cfg["electrodes"]
    picks = [names.index(c.upper()) for c in channels]
    traces = {r: (x[:, picks], labels, samples)
              for r, (x, labels, samples) in recordings.items()}
    fig = Figure(figsize=(13, 3.1), layout="constrained")
    ax = fig.subplots()
    for i, (run, (_, labels, samples)) in enumerate(traces.items()):
        for k, (a, b) in enumerate(samples):
            y = 2-i
            ax.barh(y, (b-a)/fs, left=a/fs, height=.64,
                    color=COLORS[labels[k//2] if k%2 else "T0"])
            if k%2:
                ax.text((a+b)/(2*fs), y, str(k//2+1), ha="center", va="center",
                        color="white", fontsize=9)
    ax.set(yticks=[2, 1, 0], yticklabels=list(traces), xlim=(0, 125),
           xticks=np.arange(0, 126, 10), xlabel="Seconds from run start   /   Numbers identify pairs")
    ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(COLORS.values(),
              ["T0   Rest", "T1   Left fist", "T2   Right fist"])],
              loc="lower right", bbox_to_anchor=(1, 1), ncol=3, frameon=False)
    ax.set_title("S001   /   Cue sequence", loc="left", weight="bold")
    fig.savefig(folder / "01_timeline.png", dpi=145)

    fig = Figure(figsize=(13, 5), layout="constrained")
    axes = fig.subplots(3, 1, sharex=True, sharey=True)
    for ax, (run, (data, labels, _)) in zip(axes, traces.items()):
        spans = np.stack([np.ptp(data[:, :, :672], axis=-1),
                          np.ptp(data[:, :, 672:], axis=-1)], axis=1).reshape(30, 3)
        for i, span in enumerate(spans):
            color = COLORS[labels[i//2]] if i%2 else "#617489"
            ax.bar(i//2+1 + (np.arange(3)-1)*.125 + (.21 if i%2 else -.21),
                   span, width=.114, color=color)
        ax.set_ylabel(run+"   /   µV")
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=.25)
        ax.set(xticks=range(1, 16), xlim=(.45, 15.55))
    axes[0].set_title("Gray = rest     Teal = left fist     Orange = right fist      •      Each group reads C3, Cz, C4 from left to right")
    fig.suptitle("S001   /   Peak-to-peak voltage by epoch", weight="bold", fontsize=15)
    axes[-1].set_xlabel("Pair within run")
    fig.savefig(folder / "02_voltage_ranges.png", dpi=150)

    limit = np.ceil(max(np.abs(d).max() for d, _, _ in traces.values()) / 10)*10
    for n, (run, (data, labels, _)) in enumerate(traces.items(), 3):
        fig = Figure(figsize=(16, 21), layout="constrained")
        axes = fig.subplots(15, 3, sharex=True, sharey=True)
        t = (np.arange(data.shape[-1])-672)/fs
        for j, row in enumerate(axes):
            color = COLORS[labels[j]]
            hand = "L" if labels[j] == "T1" else "R"
            row[0].set_ylabel(f"{j+1:02}  {hand}", rotation=0, labelpad=24,
                              weight="bold", color=color)
            for k, ax in enumerate(row):
                if j == 0:
                    ax.set_title(channels[k], weight="bold")
                ax.axvspan(0, 4.1, color=color, alpha=.06)
                ax.axvline(0, color=color, lw=1)
                ax.axhline(0, color="#ccd3d8", lw=.6)
                ax.plot(t, data[j, k], color="#193952", lw=.55)
                ax.set(xlim=(-4.2, 4.1), ylim=(-limit, limit), yticks=[-limit/2, 0, limit/2])
                ax.spines[["top", "right"]].set_visible(False)
        fig.suptitle(f"S001   /   {run}     Raw EEG (µV)     •     Rest before zero, cued movement shaded     •     L = left, R = right", weight="bold")
        fig.supxlabel("Seconds from cue onset")
        fig.savefig(folder / f"{n:02}_{run}_pairs.png", dpi=135)

    fig = Figure(figsize=(14, 8), layout="constrained")
    axes = fig.subplots(5, 3, sharex=True, sharey=True)
    for col, (run, pair) in enumerate([("R07", 3), ("R07", 6), ("R11", 15)]):
        data, labels, _ = recordings[run]
        label = labels[pair-1]
        axes[0, col].set_title(f"{run}   /   Pair {pair}   /   {label}")
        for row, name in enumerate(["Fp1", *channels, "O2"]):
            ax = axes[row, col]
            ax.axvspan(0, 4.1, color=COLORS[label], alpha=.09)
            ax.axvline(0, color=COLORS[label])
            ax.plot(t, data[pair-1, names.index(name.upper())], lw=.65, color="#193952")
            ax.set_xlim(-4.2, 4.1)
            ax.grid(alpha=.2)
            if col == 0:
                ax.set_ylabel(name)
    fig.suptitle("S001   /   Three largest scalp voltage ranges   •   Raw µV   •   Movement shaded", weight="bold")
    fig.supxlabel("Seconds from cue onset")
    fig.savefig(folder / "06_extremes.png", dpi=120)
