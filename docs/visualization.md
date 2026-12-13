# Plotting EEG recordings

Run the commands below in PowerShell from the project root, where `eegdata`, `data_visualization`, and `.venv` live. See the [dataset guide](dataset.md) for the run numbers, electrodes, and event codes.

## First plot

Use the existing virtual environment to compare imagined hand movements with rest.

```powershell
.\.venv\Scripts\Activate.ps1
python data_visualization/psd.py S001R04 --events
```

You should see C3 and C4 side by side, each with three curves. Use the plot toolbar to zoom, reset the view, or save a figure. Close the window to return to the terminal.

If activation is blocked, replace `python` in any command with `.\.venv\Scripts\python.exe`. For a fresh checkout, create and populate the environment first.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Choose a view

| Question | Script | Default channels |
|---|---|---|
| How do scalp amplitudes change during each cue? | [replay.py](../data_visualization/replay.py) | C3 and C4 traces, all 64 scalp channels |
| When did each cue occur? | [time_series.py](../data_visualization/time_series.py) | All 64 |
| Which frequencies carry the most power across the run? | [psd.py](../data_visualization/psd.py) | All 64 plus their mean |
| How does power change with imagined hand movement? | `psd.py --events` | C3 and C4 |

## Select channels

All three scripts take a recording ID or EDF path first. Keep the run suffix in filenames so the scripts can interpret events. Follow `-c` or `--channel` with one or more names separated by spaces. Use the flag once and leave out commas. Omit it for the defaults above.

```powershell
python data_visualization/replay.py S001R04 -c C3 C4 Cz FC3 FC4
python data_visualization/time_series.py S001R04 --channel C3 C4 Cz
python data_visualization/psd.py S001R04 -c C3 C4 Cz
python data_visualization/psd.py S001R04 --events -c C3 C4 Cz
```

Names are case-insensitive. The scripts ignore trailing periods and keep the first occurrence of each electrode in the order given. In replay, the selection changes only the scrolling traces. The scalp map always shows all 64 electrodes.

## Replay a recording

```powershell
python data_visualization/replay.py S001R04
python data_visualization/replay.py S001R04 -c C3
```

Playback runs at recording speed. The top plot shows the last eight seconds with the newest samples on the right. Press **Space** to pause or resume, **← / →** to jump five seconds, or **Home** to return to the start. Space replays a finished recording.

The hands follow the annotations. Red indicates a left fist and green a right fist. Both close for a both-fists cue. Both remain open during rest, baseline, and foot cues. The header distinguishes movement from imagery. The hands represent the instructed task, not a prediction or a measurement of finger motion.

The head shows schematic electrode positions with the nose at the top. Each cloud grows and shifts from blue toward pink as the channel's recent amplitude increases. The measure is RMS voltage after subtracting the mean of the trailing half-second window. Each electrode uses its own 10th and 95th percentiles across the recording as the color limits. Compare changes over time within an electrode. Equal colors on two electrodes can represent different voltages. Eye movements, muscle activity, and other artifacts can also increase the glow.

## View voltage over time

```powershell
python data_visualization/time_series.py S001R04
python data_visualization/time_series.py eegdata/S001/S001R04.edf -c C3
```

The horizontal axis shows seconds from the beginning of the recording. Shaded spans follow the actual annotation durations. Gray marks T0, blue marks T1, and orange marks T2. Read the legend for the selected run's task labels.

Up to 16 traces share one column. Larger selections split into two columns. In multi-channel views, each trace is centered on its own median and shifted vertically for readability. The title reports the spacing between rows in µV. Use the single-channel view to read voltage directly in µV.

## View the whole-run spectrum

```powershell
python data_visualization/psd.py S001R04
python data_visualization/psd.py S001R04 --channel C4
```

Power spectral density (PSD) shows how signal power is distributed across frequencies. The horizontal axis runs from zero to half the sampling rate, usually 80 Hz. The vertical axis uses a logarithmic scale in µV²/Hz. A higher curve at a given frequency means more power per Hz there.

In the 64-channel overview, faint blue curves represent individual electrodes and the orange curve is their average PSD. For a smaller group of two or more channels, the legend identifies each curve and a dashed black line shows the selected group's mean. This view combines all conditions. The script uses Welch's method with four-second Hann windows, 50% overlap, and 0.25 Hz between frequency bins.

## Compare rest and imagined hand movements

```powershell
python data_visualization/psd.py S001R04 --events
python data_visualization/psd.py S001R08 --events -c C4
python data_visualization/psd.py S001R12 --events
```

Only **R04, R08, and R12** use the required left/right imagery cues. The comparison uses a shared vertical scale across panels. Compare the curves at the same frequency within each electrode, then check whether the pattern repeats in another run.

| Curve | Condition | Trials in S001R04 |
|---|---|---|
| Gray | T0 · Rest | 15 |
| Blue | T1 · Imagined left hand | 8 |
| Orange | T2 · Imagined right hand | 7 |

The script takes the first four seconds of each annotated interval and skips incomplete trials. Within each trial it estimates PSD using two-second Hann windows with 50% overlap, giving 0.5 Hz between bins. It then averages trial spectra separately for each condition. The legend's **n** counts included trials. No window crosses a cue boundary.

## Troubleshooting

| Message or symptom | What to check |
|---|---|
| Cannot find EDF recording | Use the full ID, including leading zeros, or quote an EDF path containing spaces. |
| Unknown channel | Check each name against the printed list. Use spaces between names, as in `-c C3 C4`. |
| No complete four-second trials | Inspect the annotation durations in the [Python example](dataset.md#inspect-a-file-in-python). The comparison needs at least one complete trial per condition. |
| No plot window | Run in a local desktop terminal with an interactive Matplotlib backend. A headless backend such as Agg cannot open a window. |

Use `python data_visualization/time_series.py --help` or `python data_visualization/psd.py --help` to check the available arguments.
