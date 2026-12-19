"""Extract complete, unfiltered T0 and T1/T2 pairs from the shared EDF files."""
import csv
import hashlib
import json
import os
from pathlib import Path
import platform

os.environ.setdefault("MNE_LOGGING_LEVEL", "WARNING")
os.environ.setdefault("MNE_DONTWRITE_HOME", "true")
import matplotlib
import mne
import numpy as np
from visualization import plot_review

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def extract(cfg, run, rows):
    subject = cfg["subject"]
    path = ROOT.parents[2] / "eegdata" / subject / f"{subject}{run}.edf"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != cfg["sha256"][run]:
        raise ValueError(f"Unexpected source file {path}")
    raw = mne.io.read_raw_edf(path, preload=True)
    names = [name.rstrip(".").upper() for name in raw.ch_names]
    picks = [names.index(c.upper()) for c in cfg["electrodes"]]
    fs = cfg["sampling_hz"]
    x = raw.get_data(units="uV")
    if (raw.info["sfreq"] != fs or len(set(names)) != 64 or
            x.shape != (64, 125 * fs) or not np.isfinite(x).all()):
        raise ValueError(f"{run} recording failed inspection")

    events = raw.annotations
    labels = np.asarray(events.description[1::2], dtype="U2")
    if (len(events) != 30 or not np.all(events.description[::2] == "T0")
            or [np.sum(labels == t) for t in ("T1", "T2")] != cfg["counts"][run]):
        raise ValueError(f"{run} unexpected annotation sequence")
    bounds = np.column_stack((events.onset, events.onset + events.duration)) * fs
    samples = np.rint(bounds).astype(int)
    if (not np.allclose(bounds, samples, rtol=0, atol=1e-6)
            or samples[0, 0] != 0 or samples[-1, 1] > raw.n_times
            or not np.array_equal(samples[1:, 0], samples[:-1, 1])
            or not np.all(np.diff(samples, axis=1).reshape(-1, 2) == [672, 656])):
        raise ValueError(f"{run} inconsistent sample boundaries")

    rest, move = [np.stack([x[:, a:b] for a, b in part])
                  for part in (samples[::2], samples[1::2])]
    end = int(samples[-1, 1])
    output = ROOT / "data" / f"{path.stem}.npz"
    np.savez_compressed(output, rest_uV=rest, movement_uV=move, channels=names,
                        sampling_hz=fs, movement_labels=labels,
                        rest_start=samples[::2, 0], cue_sample=samples[1::2, 0],
                        movement_stop=samples[1::2, 1])
    with np.load(output) as saved:
        paired = np.concatenate([saved["rest_uV"], saved["movement_uV"]], axis=-1)
        np.testing.assert_array_equal(paired.transpose(1, 0, 2).reshape(64, -1), x[:, :end])

    for i, (a, b) in enumerate(samples):
        j = i // 2
        span = np.ptp(x[:, a:b], axis=1)
        row = dict(run=run, pair=j+1, label=events.description[i],
                   hand="left" if labels[j] == "T1" else "right",
                   previous_label=labels[j-1] if j else "",
                   start_sample=a, stop_exclusive=b, onset_s=a/fs, duration_s=(b-a)/fs,
                   flat_channels=" ".join(np.array(names)[span == 0]),
                   max_channel=names[span.argmax()], max_ptp_uV=round(span.max(), 2))
        for c, p in zip(cfg["electrodes"], picks):
            row[c+"_ptp_uV"] = round(span[p], 2)
        rows.append(row)
    summary = dict(sha256=digest, channels=names, sampling_hz=fs,
                   samples_per_channel=int(raw.n_times), annotated_samples=end,
                   tail_samples=int(raw.n_times)-end,
                   nonzero_tail_frames=int(np.any(x[:, end:] != 0, axis=0).sum()),
                   all_finite=True, verified_reconstruction=True)
    return summary, (paired, labels, samples)


def main():
    cfg = json.loads((ROOT / "config/experiment.json").read_text())
    (ROOT / "data").mkdir(exist_ok=True)
    (RESULTS / "figures").mkdir(parents=True, exist_ok=True)
    rows, runs, traces = [], {}, {}
    for run in sorted(cfg["counts"]):
        runs[run], traces[run] = extract(cfg, run, rows)
    with (RESULTS / "epochs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    info = dict(subject=cfg["subject"], python=platform.python_version(),
                numpy=np.__version__, mne=mne.__version__, matplotlib=matplotlib.__version__,
                runs=runs)
    (RESULTS / "inspection.json").write_text(json.dumps(info, indent=2)+"\n")
    names = runs["R03"]["channels"]
    if any(r["channels"] != names for r in runs.values()):
        raise ValueError("Inconsistent channel order")
    plot_review(cfg, traces, names, RESULTS / "figures")


if __name__ == "__main__":
    main()
