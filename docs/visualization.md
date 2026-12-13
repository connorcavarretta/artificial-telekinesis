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
| When did each cue occur? | [time_series.py](../data_visualization/time_series.py) | All 64 |
| Which frequencies carry the most power across the run? | [psd.py](../data_visualization/psd.py) | All 64 plus their mean |
| How does power change with imagined hand movement? | `psd.py --events` | C3 and C4 |

Both scripts require a recording ID or an EDF path. Add `--channel C3` or `-c C3` for a single electrode. Names are case-insensitive. Keep the original run suffix in filenames so the scripts can interpret the events.

## View voltage over time

```powershell
python data_visualization/time_series.py S001R04
python data_visualization/time_series.py eegdata/S001/S001R04.edf -c C3
```

The horizontal axis shows seconds from the beginning of the recording. Shaded spans follow the actual annotation durations. Gray marks T0, blue marks T1, and orange marks T2. Read the legend for the selected run's task labels.

The overview splits the electrodes into two columns. Each trace is centered on its own median and shifted vertically for readability. The title reports the spacing between rows in µV. Use the single-channel view to read voltage directly in µV.

## View the whole-run spectrum

```powershell
python data_visualization/psd.py S001R04
python data_visualization/psd.py S001R04 --channel C4
```

Power spectral density (PSD) shows how signal power is distributed across frequencies. The horizontal axis runs from zero to half the sampling rate, usually 80 Hz. The vertical axis uses a logarithmic scale in µV²/Hz. A higher curve at a given frequency means more power per Hz there.

In the overview, faint blue curves represent individual electrodes and the orange curve is their average PSD. This view combines all conditions. The script uses Welch's method with four-second Hann windows, 50% overlap, and 0.25 Hz between frequency bins.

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
| Unknown channel | Choose one name from the list printed by the script. Omit `-c` to restore the default view. |
| No complete four-second trials | Inspect the annotation durations in the [Python example](dataset.md#inspect-a-file-in-python). The comparison needs at least one complete trial per condition. |
| No plot window | Run in a local desktop terminal with an interactive Matplotlib backend. A headless backend such as Agg cannot open a window. |

Use `python data_visualization/time_series.py --help` or `python data_visualization/psd.py --help` to check the available arguments.
