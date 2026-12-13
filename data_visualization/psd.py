"""Plot whole-recording or event-specific Welch power spectral density."""

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import welch

from time_series import load_recording, recording_parser


def plot_events(name, raw):
    if not name.endswith(("R04", "R08", "R12")):
        raise ValueError("Left/right hand imagery requires R04, R08 or R12.")
    channels = raw.ch_names if len(raw.ch_names) == 1 else ["C3", "C4"]
    data = raw.get_data(picks=channels, units="uV")
    fs = raw.info["sfreq"]
    conditions = {
        "T0": ("Rest", "#475569"),
        "T1": ("Imagined left hand", "#0072b2"),
        "T2": ("Imagined right hand", "#cc5100"),
    }
    trials = {code: [] for code in conditions}
    # Keep equal-length trials separate so no Welch window crosses a cue.
    size = round(4 * fs)
    for event in raw.annotations:
        code = event["description"]
        start = round(event["onset"] * fs)
        if code in trials and event["duration"] >= 4 and 0 <= start <= raw.n_times - size:
            trials[code].append(data[:, start:start + size])
    for code, epochs in trials.items():
        if not epochs:
            raise ValueError(f"No complete four-second trials for {code}.")

    fig, axes = plt.subplots(1, len(channels), sharey=True, squeeze=False,
                             figsize=(7 * len(channels), 5.5))
    window = round(2 * fs)
    for code, (label, color) in conditions.items():
        freq, power = welch(np.stack(trials[code]), fs=fs, window="hann",
                            nperseg=window, noverlap=window // 2, scaling="density")
        mean = power.mean(axis=0)
        for ax, spectrum in zip(axes[0], mean):
            ax.semilogy(freq, spectrum, color=color, lw=1.7,
                        label=f"{label} (n={len(trials[code])})")
    for ax, channel in zip(axes[0], channels):
        ax.set(title=channel, xlabel="Frequency (Hz)", xlim=(0, fs / 2))
        ax.grid(alpha=.2)
        ax.tick_params(labelleft=True)
    axes[0, 0].set_ylabel("Mean power spectral density (µV²/Hz)")
    fig.suptitle(f"{name}   |   Hand motor imagery", fontsize=16)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center",
               bbox_to_anchor=(.5, .93), ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, .86))
    return fig


def plot_psd(name, raw):
    fs = raw.info["sfreq"]
    # Four seconds gives 0.25 Hz bin spacing for the EEGMMIDB recordings.
    window = min(round(4 * fs), raw.n_times)
    freq, power = welch(raw.get_data(units="uV"), fs=fs, window="hann",
                        nperseg=window, noverlap=window // 2, scaling="density")
    fig, ax = plt.subplots(figsize=(12, 6), layout="constrained")
    if len(power) == 1:
        ax.semilogy(freq, power[0], color="#14577c", label=raw.ch_names[0])
    else:
        lines = ax.semilogy(freq, power.T, color="#3479a3", alpha=.18, lw=.8)
        lines[0].set_label(f"Individual electrodes ({len(power)})")
        ax.semilogy(freq, power.mean(axis=0), color="#ae4518", lw=2,
                    label="Mean across electrodes")
    ax.set(title=f"{name}  |  Welch power spectral density  |  {fs:g} Hz sampling",
           xlabel="Frequency (Hz)", ylabel="Power spectral density (µV²/Hz)",
           xlim=(0, fs / 2))
    ax.grid(alpha=.25)
    ax.legend()
    return fig


if __name__ == "__main__":
    parser = recording_parser(__doc__)
    parser.add_argument("--events", action="store_true",
                        help="Compare rest and hand imagery on C3 and C4 or --channel (R04/R08/R12)")
    args = parser.parse_args()
    name, raw = load_recording(parser, args)
    try:
        (plot_events if args.events else plot_psd)(name, raw)
    except ValueError as error:
        parser.error(str(error))
    plt.show()
