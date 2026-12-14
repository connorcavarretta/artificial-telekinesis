"""Filter each continuous baseline independently, preserving channel order."""
import csv
import numpy as np
import scipy
from scipy.signal import butter, sosfiltfilt

from visualization import plot_filtered


def preprocess(config, runs, signals, picks, root):
    folder = root / "data"
    folder.mkdir(exist_ok=True)
    rows = []
    filtered = {}
    masks = {}
    for run, raw in signals.items():
        info = runs[run]
        fs = info["sampling_hz"]
        n = raw.shape[1]
        annotation = info["annotations"][0]
        if (annotation["onset_s"] != 0 or annotation["label"] != "T0"
                or round(annotation["duration_s"] * fs) != n):
            raise ValueError(f"{run}: baseline extent differs from annotation")
        sos = butter(config["butterworth_order"], config["bandpass_hz"],
                     fs=fs, btype="bandpass", output="sos")
        clean = sosfiltfilt(sos, raw, axis=-1, padtype="odd", padlen=round(3 * fs))
        if not np.isfinite(clean).all():
            raise ValueError(f"{run}: nonfinite filter output")
        filtered[run] = clean
        flagged = np.zeros(n, dtype=bool)
        for a, b in config["possible_artifact_s"].get(run, []):
            flagged[round(a * fs):round(b * fs)] = True
        np.savez_compressed(folder / f"{config['subject']}{run}.npz",
                            eeg_uV=clean, channels=info["channels"], sampling_hz=fs,
                            possible_artifact=flagged, sos=sos, scipy=scipy.__version__)
        masks[run] = flagged
        for ch in picks[run]:
            rows.append([run, info["channels"][ch], n, int(flagged.sum()),
                         *[round(float(metric(x[ch])), 2) for metric in (np.std, np.ptp)
                           for x in (raw, clean)]])
    with (root / "results/filter_qc.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["run", "channel", "samples", "flagged_samples", "raw_sd_uV",
                         "filtered_sd_uV", "raw_ptp_uV", "filtered_ptp_uV"])
        writer.writerows(rows)
    plot_filtered(config, runs, signals, filtered, picks, root / "results/figures")
    return filtered, masks
