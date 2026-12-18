# EXP-008 — Embedded control with alpha blocking

Can a single occipital EEG channel drive an LED that turns on when the user closes their eyes? [EXP-001](../../preliminary/EXP-001_Alpha_Blocking/README.md) found lower alpha power with eyes open in S001. Our hypothesis is that a threshold calibrated to each user can distinguish the two conditions more reliably than a fixed threshold.

**The HERO completed the full 122-second S001 USB replay.** All 17,600 LED decisions matched both the desktop C++ simulation and an independent Python/SciPy reference. The laptop simulated the analog front end and ADC from prerecorded Oz data. The physical HERO ran all four C++ classes.

## S001 hardware results

The HERO processed 19,520 samples at 160 Hz. Calibration used the first 1,920 samples (12 seconds). Each remaining 55-second segment contained 8,800 decisions.

| Measure | HERO | Desktop C++ | Python/SciPy |
|---|---:|---:|---:|
| Calibration threshold | 584.12 µV² | 584.12 µV² | 584.12 µV² |
| R01 · LED off while labeled open (12–67 s) | 98.63% | 98.63% | 98.63% |
| R02 · LED on while labeled closed (67–122 s) | 98.42% | 98.42% | 98.42% |
| Balanced accuracy against recording labels | 98.52% | 98.52% | 98.52% |

The LED turned on briefly at 31.35 s during R01. After the switch to R02 at 67 s, it turned on at 67.87 s and stayed on until playback ended. The application then switched the output off.

![Full 122-second replay showing reference power and matching HERO and SciPy LED timelines](docs/images/S001_hero_full.png)

[Inspect the transition plots, sample counts and simulation comparison](docs/progress.md#s001-hardware-test)

## Run S001 on the HERO

Use the HERO and a USB data cable only. Leave electrodes disconnected. The tested HERO already has the sketch installed. For a new board or firmware update, follow the [build and upload guide](firmware/README.md).

1. Connect the board and close Arduino Serial Monitor. Check that the [dataset](../../../docs/dataset.md) includes `eegdata/S001/S001R01.edf` and `eegdata/S001/S001R02.edf`.
2. From the repository root, run these commands in PowerShell using the project virtual environment.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd experiments\trials\EXP-008_Embedded_Control_Alpha_Blocking
python -m serial.tools.list_ports -v
python pythondev/hero_live.py
```

3. Select **S001**, choose the HERO’s port under **Connection** (COM3 in this test), and press **Start**. Use **Refresh** if you connected after opening the app. **Desktop preview** runs locally without the board.
4. Allow 12 seconds for calibration. Watch the open-eye segment until 67 s, then the closed-eye segment until 122 s. The eyes follow the recording label. The green strip shows the controller’s decisions. **Stop** ends playback and switches off the LED.

## Desktop results across 109 subjects

| Measure | Result | Population |
|---|---:|---|
| First calibration passed | 88/109 (80.73%) | All subjects |
| Retry required | 21/109 | No LED decision scored |
| LED off during R01, eyes open | 92.14% | 88 accepted subjects |
| LED on during R02, eyes closed | 69.33% | 88 accepted subjects |
| Mean balanced accuracy | 80.73% | 88 accepted subjects |
| C++ and Python LED disagreements | 0/1,548,160 | All scored samples |

The two 80.73% values coincide after rounding. The first measures how many people passed calibration. The second averages the two condition accuracies for each accepted subject and gives each subject equal weight. The main limitation was missed eyes-closed activity.

![LED timelines for R01 and R02 with retries in gray, condition accuracies and individual balanced accuracies](docs/images/eye_pipeline.png)

[Experiment log and intermediate plots](docs/progress.md) · [Per-subject results](results/subjects.csv) · [Reproduction guide](pythondev/README.md)

## Method

The replay uses Oz at 160 Hz from both baseline runs for S001–S109 in [PhysioNet EEGMMIDB 1.0.0](https://physionet.org/content/eegmmidb/1.0.0/). Python models the Olimex SHIELD-EKG-EMG and HERO ADC, then sends reconstructed samples in µV to the desktop C++ runner.

1. [BandpassFilter](algorithm/src/BandpassFilter.cpp) isolates 8–13 Hz. [PowerEstimator](algorithm/src/PowerEstimator.cpp) exponentially averages squared samples with a 0.5 s time constant.
2. [EyeCalibration](algorithm/src/EyeCalibration.cpp) skips one second and averages the next five seconds for each state, open first. Both means must be finite and positive. Closed power must be at least 1.25 times open power. Otherwise the user needs a new calibration.
3. The threshold is the geometric mean of the two powers. [EyeController](algorithm/src/EyeController.cpp) starts off, activates after 80 consecutive samples at or above threshold and turns off on the first sample below it. The output is a Boolean for the sketch to send to the LED.
4. The runner keeps independent filter and power histories for the two EDF files. It scores each run from second six to the end, resetting the controller between runs. No extra sliding average or blink suppression is active.

Personal calibration improved the cohort average in the [duration comparison](results/duration.csv). These recordings cannot establish live switching latency or identify individual blinks. The same cohort informed parameter selection, so the results are exploratory.

## Deployment checklist

- [x] Verify filtering, power estimation, calibration and LED logic on desktop.
- [x] Compare the integrated C++ implementation with a Python reference on 218 recordings.
- [x] Compile the USB replay sketch for the classic Uno-compatible HERO.
- [x] Upload to the HERO, calibrate over USB and verify all 122 s of S001 against the desktop sketch and SciPy.
- [ ] Exercise a calibration retry on the board and independently measure physical timing.
- [ ] Check the ADC reference before analog acquisition.
- [ ] Complete the [electrical safety and laptop monitoring review](docs/progress.md#before-hardware-deployment) before human-connected testing.
- [ ] Validate real-time control with independently labeled eye transitions and document the results.
