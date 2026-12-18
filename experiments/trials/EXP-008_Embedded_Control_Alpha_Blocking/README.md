# EXP-008 — Embedded control with alpha blocking

Can a single occipital EEG channel drive an LED that turns on when the user closes their eyes? [EXP-001](../../preliminary/EXP-001_Alpha_Blocking/README.md) found lower alpha power with eyes open in S001. Our hypothesis is that a threshold calibrated to each user can distinguish the two conditions more reliably than a fixed threshold.

**Desktop replay is complete.** The four C++ classes ran together on simulated acquisition data for all 109 subjects. Arduino compilation, live operation and electrical safety evaluation are still pending.

## Results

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
- [ ] Build for the HERO and verify AVR compatibility, SRAM use, ADC reference, sample timing and calibration cues.
- [ ] Bench-test with a simulated input, including continuous state transitions and retries.
- [ ] Complete the [electrical safety and laptop monitoring review](docs/progress.md#before-hardware-deployment) before human-connected testing.
- [ ] Validate real-time control with independently labeled eye transitions and document the results.
