"""Plot EEGMMIDB traces. Run with --help for recording and channel options."""

import argparse
from pathlib import Path
import re

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import mne
import numpy as np


def recording_parser(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("recording", help="EDF path or recording ID such as S001R04")
    parser.add_argument("-c", "--channel", nargs="+", metavar="CH",
                        type=lambda ch: ch.strip().rstrip(".").upper(),
                        help="One or more space-separated electrodes, e.g. -c C3 C4 Cz")
    return parser


def load_recording(parser, args, *, keep_all=False):
    path = Path(args.recording)
    if not path.is_file():
        name = path.stem.upper()
        if re.fullmatch(r"S\d{3}R\d{2}", name) and path.parent == Path("."):
            path = Path(__file__).resolve().parents[1] / "eegdata" / name[:4] / f"{name}.edf"
    if not path.is_file() or path.suffix.lower() != ".edf":
        parser.error(f"Cannot find EDF recording: {path}")

    raw = mne.io.read_raw_edf(path, verbose="ERROR")
    raw.rename_channels(lambda ch: ch.rstrip(".").upper())
    if args.channel is not None:
        args.channel = list(dict.fromkeys(args.channel))
        for channel in args.channel:
            if channel not in raw.ch_names:
                parser.error(f"Unknown channel {channel!r}. Choose from {', '.join(raw.ch_names)}")
        if not keep_all:
            raw.pick(args.channel)
    return path.stem.upper(), raw


def event_labels(name):
    # https://physionet.org/content/eegmmidb/1.0.0/
    match = re.search(r"R(\d{2})$", name)
    run = int(match[1]) if match else 0
    if run in (1, 2):
        return ("Eyes open" if run == 1 else "Eyes closed"), {"T0": "Baseline"}
    if 3 <= run <= 14:
        task = "Motor imagery" if run % 2 == 0 else "Movement"
        if run in (3, 4, 7, 8, 11, 12):
            return task, {"T0": "Rest", "T1": "Left fist", "T2": "Right fist"}
        return task, {"T0": "Rest", "T1": "Both fists", "T2": "Both feet"}
    return "EEG", {}


def plot_time_series(name, raw):
    data = raw.get_data(units="uV")
    single = len(data) == 1
    task, labels = event_labels(name)
    colors = {"T0": "#e4e9ef", "T1": "#78c9ed", "T2": "#ffb667"}
    groups = np.array_split(np.arange(len(data)), 1 if len(data) <= 16 else 2)
    fig, axes = plt.subplots(1, len(groups), squeeze=False, sharex=True,
                             figsize=(14, 5) if single else (16, 9))
    # Use one common scale so amplitudes remain comparable across electrodes.
    centered = data - np.median(data, axis=1, keepdims=True)
    gap = max(1, np.ceil(2 * np.percentile(abs(centered), 99) / 10) * 10)
    legend = {}
    for ax, indices in zip(axes[0], groups):
        for event in raw.annotations:
            code = event["description"]
            start = event["onset"]
            color = colors.get(code, "#c7b6ec")
            ax.axvspan(start, start + event["duration"], color=color, alpha=.48, lw=0)
            legend[code] = Patch(color=color, label=f"{code}  {labels.get(code, '')}")
        if single:
            ax.plot(raw.times, data[0], lw=.65, color="#143853")
            ax.set_ylabel(f"{raw.ch_names[0]} (µV)")
        else:
            offsets = -gap * np.arange(len(indices))
            ax.plot(raw.times, centered[indices].T + offsets, lw=.4, color="#143853")
            ax.set_yticks(offsets, [raw.ch_names[i] for i in indices], fontsize=8)
            ax.set_ylim(offsets[-1] - gap, gap)
        ax.set_xlim(0, raw.n_times / raw.info["sfreq"])
        ax.set_xlabel("Time (s)")
        ax.grid(axis="x", alpha=.25)
    scale = "" if single else f"  |  Median-centered, {gap:g} µV between rows"
    fig.suptitle(f"{name}  |  {task}{scale}")
    if legend:
        fig.legend(handles=[legend[k] for k in sorted(legend)], loc="upper center",
                   bbox_to_anchor=(.5, .94), ncol=len(legend), frameon=False)
    fig.tight_layout(rect=(0, 0, 1, .86 if single else .89))
    return fig


if __name__ == "__main__":
    parser = recording_parser(__doc__)
    plot_time_series(*load_recording(parser, parser.parse_args()))
    plt.show()
