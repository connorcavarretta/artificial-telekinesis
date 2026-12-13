# EEG Motor Movement/Imagery Dataset

Start with **S001R04** to study imagined hand movements. Choose **C3** and **C4** to compare two scalp locations. Use **T0**, **T1**, and **T2** to separate rest, imagined left-hand movement, and imagined right-hand movement in that run. The [visualization guide](visualization.md) shows how to plot all three conditions.

## Find a recording

This project uses [PhysioNet EEGMMIDB 1.0.0](https://www.physionet.org/content/eegmmidb/1.0.0/). The local copy has 109 participants with 14 runs each, for 1,526 recordings. Each run is a separate file. A trial is one interval within a run.

In `eegdata/S001/S001R04.edf`, **S001** identifies participant 1 and **R04** identifies run 4. The same run numbers describe the same tasks across participants.

| File under `eegdata/` | What it contains |
|---|---|
| `S001/S001R04.edf` | An EDF+ recording with 64 simultaneous EEG signals and embedded event annotations |
| `S001/S001R04.edf.event` | The same annotations in a separate format for PhysioToolkit. The Python scripts read the EDF alone. |
| [64_channel_sharbrough.png](../eegdata/64_channel_sharbrough.png) | A scalp map showing where the electrodes sit |
| `RECORDS` and `SHA256SUMS.txt` | Recording inventory and file checksums |

## Choose a task and decode its events

During task runs a visual cue asked the participant to perform a movement or imagine performing it. They relaxed between cues. Each annotation gives an **onset** in seconds, a **duration** in seconds, and a **description** such as `T1`. The run number determines what the description means.

| Runs | Instructions | T0 | T1 | T2 |
|---|---|---|---|---|
| R01 | Eyes open | Baseline | — | — |
| R02 | Eyes closed | Baseline | — | — |
| R03, R07, R11 | Move | Rest | Left fist | Right fist |
| **R04, R08, R12** | **Imagine moving** | **Rest** | **Left fist** | **Right fist** |
| R05, R09, R13 | Move | Rest | Both fists | Both feet |
| R06, R10, R14 | Imagine moving | Rest | Both fists | Both feet |

The [PhysioNet protocol](https://www.physionet.org/content/eegmmidb/1.0.0/#methods) describes roughly one minute per baseline and two minutes per task run. Use the recorded timings when extracting trials. For example, S001R04 starts with 4.2 seconds of T0 followed by 4.1 seconds of T2. That second interval represents imagined right-hand movement on **every** channel.

Keep the run ID alongside each code. Pooling every T1 across the dataset would mix real and imagined actions as well as left-fist and both-fist trials. For a rest comparison within a task, use the T0 intervals from that same run.

## Read electrode names

An electrode name tells you **where** the signal was measured. An event code tells you **when** a condition occurred. In particular, C4 records continuously during both left- and right-hand trials.

The dataset uses the international 10–10 layout. In the [electrode naming convention](https://www.ncbi.nlm.nih.gov/books/NBK390342/), odd numbers indicate the participant's left side, even numbers the right side, and z the midline.

| Examples | Scalp location |
|---|---|
| C3, Cz, C4 | Left central, central midline, right central |
| Fp1, Fp2, F3, F4 | Frontopolar and frontal |
| FC3, CP3 | Frontocentral and centroparietal, on either side of C3 along the front-to-back axis |
| T7, T8 | Temporal |
| P3, P4, O1, O2 | Parietal and occipital |

The EDF stores some names with padding, such as `C3..`. All three visualization tools remove trailing periods and convert names to uppercase. Use [`-c C3 C4 Cz`](visualization.md#select-channels) to select multiple electrodes. Use the printed channel names when working directly with MNE.

## Inspect a file in Python

Run this from the project root in the project environment. MNE returns a matrix with one row per selected channel and one column per time sample.

```python
import mne

raw = mne.io.read_raw_edf("eegdata/S001/S001R04.edf", verbose=False)
raw.rename_channels(lambda name: name.rstrip(".").upper())
fs = raw.info["sfreq"]
print(fs, raw.n_times / fs, raw.ch_names)
print(raw.annotations[:3])

event = raw.annotations[1]  # Second interval in this file
start = round(event["onset"] * fs)
stop = round((event["onset"] + event["duration"]) * fs)
trial = raw.get_data(picks=["C3", "C4"], start=start, stop=stop, units="uV")
print(event["description"], trial.shape)  # T2 (2, 656)
```

MNE returns EEG in volts by default. The example requests microvolts (µV), matching the plots. The stop index is exclusive.

**Check the sampling rate per file.** In this checkout, 1,490 EDF headers report 160 Hz. The 36 task runs R03–R14 from S088, S092, and S100 report 128 Hz. Four seconds therefore spans 640 or 512 samples. Before combining trials for a model, check that their sample rates, channel order, and lengths agree.
