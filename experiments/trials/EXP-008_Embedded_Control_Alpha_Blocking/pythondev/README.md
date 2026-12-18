# Reproduce EXP-008

Run these commands from the [EXP-008 directory](../README.md). Use Python 3.12 with the repository dependencies and a desktop C++ compiler. The [build helper](pipeline_helpers.py) looks for g++, clang++ or MSVC. On Windows it can locate Visual Studio C++ tools through vswhere.

For the live USB display and continuous serial replay, see the [HERO guide](../firmware/README.md).

## Full replay

Place the [PhysioNet baseline EDF files](../../../../docs/dataset.md) under the repository root, for example `eegdata/S001/S001R01.edf` and `eegdata/S001/S001R02.edf`. Each S001–S109 folder needs both runs. The scripts enumerate local subject folders. Check that the report includes 109 subjects.

With the repository virtual environment active, run the following in PowerShell.

```powershell
python -m pip install -r ../../../requirements.txt
python pythondev/test_eye_pipeline.py
```

The [integration test](test_eye_pipeline.py) rebuilds the [desktop runner](eye_pipeline_runner.cpp), simulates acquisition from the EDF files, and compares the four C++ classes to a SciPy and NumPy reference. It checks calibration decisions and thresholds, counts LED disagreements and writes these files under `bin/olimex_hero/eye_pipeline/`.

| File | Contents |
|---|---|
| `subjects.csv` | One row per person. The ratio is closed/open mean power. Thresholds are in µV². Accuracies are fractions. Blank accuracy fields indicate retry. |
| `states.npz` | Boolean LED arrays for accepted runs, keyed by recording ID. Index zero corresponds to 6 s. Each subsequent sample adds 1/160 s. |
| `cohort.png` | Timelines, condition accuracy and the distribution of subject scores. |

Expected checks for the recorded run are 88 ready, 21 retry and zero mismatches in 1,548,160 scored decisions. Inspect the printed disagreement count even when the process succeeds. See [saved results](../results/subjects.csv).

## Component and comparison tests

Run in this order to regenerate the calibration cache after an algorithm change.

```powershell
python pythondev/test_bandpass_filter.py synthetic --no-show
python pythondev/test_bandpass_filter.py dataset --no-show
python pythondev/test_power_estimator.py --no-show
python pythondev/test_power_estimator.py --edf ../../../eegdata/S001/S001R01.edf --no-show
python pythondev/tune_led_control.py
python pythondev/simulate_olimex_hero.py
python pythondev/compare_eye_thresholds.py --threshold 600
python pythondev/calibrate_eye_thresholds.py
python pythondev/test_calibration.py
```

The threshold sweep uses original Oz data. The later comparisons simulate the nominal AFE and ADC. The 600 µV² comparison writes the cache used by the duration and settling studies. Use `calibrate_eye_thresholds.py --refresh` to regenerate it independently. The full replay reads EDFs directly. The [progress log](../docs/progress.md) explains why the evaluation windows differ.

## Reproduction details

The desktop run used Windows, Visual Studio 2022 MSVC, Python 3.12.5, NumPy 2.5.5, SciPy 1.18.1, MNE 1.13.2 and Matplotlib 3.11.2. The working tree was based on `909a1c8` with additional files. The following Git blob IDs identify the versions reviewed for this report.

| File | Blob prefix |
|---|---|
| [EyeController.h](../algorithm/header/EyeController.h) | `ec539dc0e397` |
| [EyeController.cpp](../algorithm/src/EyeController.cpp) | `cb159d25bc54` |
| [eye_pipeline_runner.cpp](eye_pipeline_runner.cpp) | `f529da1cc29b` |
| [test_eye_pipeline.py](test_eye_pipeline.py) | `1468f2478273` |

The host runner buffers separate recordings for replay. Keep its vectors and desktop I/O out of the Arduino sketch. EyeCalibration assumes 160 Hz. EyeController currently truncates fractional persistence sample counts. The tested 0.5 s interval maps to exactly 80 samples. Recheck rounding for other intervals. The HERO build uses a bounded increment and expf for AVR compatibility.
