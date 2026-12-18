# EXP-008 progress

## Bandpass filter — December 17, 2026

EXP-001 found that S001’s mean occipital alpha power fell by 92.76% when the participant opened their eyes. The first step toward using that change to control an LED was to isolate the alpha band in the incoming EEG signal.

The [C++ bandpass filter](../algorithm/src/BandpassFilter.cpp) processes one sample at a time so it can work with a live EEG stream. The source and [header](../algorithm/header/BandpassFilter.h) are ready to compile. The [Python test script](../pythondev/test_bandpass_filter.py) compiled the filter on a desktop and ran two tests at 160 samples per second with an 8–13 Hz passband. **Both tests passed.**

### Synthetic signal

The input combined three equal-amplitude sine waves. The filter retained 99.63% of the 10 Hz amplitude, 4.91% at 1 Hz, and 37.08% at 18 Hz. The 10 Hz component passed almost unchanged, while some activity above the alpha band remained.

![Input and filtered waveforms, amplitude retained at each test frequency, and frequency spectra](images/bandpass_synthetic.png)

### Prerecorded EEG

The test fed the Oz channel from PhysioNet recording S001R02 through the compiled filter and an independently designed SciPy Butterworth filter. The two outputs closely matched across the recording, with a root mean square difference of 0.0000408 µV.

![C++ and SciPy outputs for S001R02 at Oz, their difference over time, and the input and output spectra](images/bandpass_dataset.png)

## Power estimator — December 17, 2026

The [C++ power estimator](../algorithm/src/PowerEstimator.cpp) squares each sample from the bandpass filter and exponentially averages the result. The tests used a 0.5-second time constant, so recent samples carry more weight and a short burst can keep the power estimate elevated after the burst ends.

The [Python test](../pythondev/test_power_estimator.py) streamed 9,760 samples per recording from S001’s Oz electrode through the compiled C++ pipeline at 160 Hz. It independently applied an 8–13 Hz Butterworth filter in SciPy, squared the output, and used SciPy’s `lfilter` to compute the exponential average. **Both recordings passed** the separate filter and estimator checks and the full pipeline comparison. The table reports the root mean square (RMS) difference between the two power traces.

| Recording | Mean C++ power (µV²) | Mean SciPy power (µV²) | RMS difference (µV²) |
| --- | ---: | ---: | ---: |
| S001R01 · Eyes open | 292.965 | 292.965 | 0.000243 |
| S001R02 · Eyes closed | 2,853.76 | 2,853.76 | 0.002493 |

Mean alpha power at Oz was **89.73% lower with eyes open**. The recordings differ clearly on average, but the R01 spike shows why a single power reading can be misleading.

### R01 · Eyes open

![Eyes-open EEG at Oz, C++ and SciPy power traces with a peak near 25 seconds, and their difference](images/power_S001R01_Oz.png)

### R02 · Eyes closed

![Eyes-closed EEG at Oz, C++ and SciPy power traces, and their difference](images/power_S001R02_Oz.png)

### Possible blink near 25 seconds in R01

Around 24.3 seconds, the frontal electrodes (Fp1, Fpz, and Fp2) showed a large, synchronized voltage swing. A short rhythmic burst appeared over the back of the head (O1, Oz, and O2). At **25.15 seconds**, estimated Oz power peaked at **2,886 µV²**, slightly above the eyes-closed mean. A blink or brief eye closure could explain the pattern, but the recording has no dedicated eye-movement channels or blink annotations to confirm it.

![R01 from 22 to 28 seconds showing the frontal voltage swing, occipital burst, and delayed peak in Oz power](images/S001R01_event.png)

### Implications for LED control

We kept short LED activations because a blink could be an interesting control input. An activation during R01 counts against agreement with the run label even if the participant briefly closed their eyes. The dataset cannot distinguish those cases.

## From a fixed threshold to personal calibration

### Simulated acquisition

The [hardware simulation](../pythondev/simulate_olimex_hero.py) uses the [Olimex specifications](https://www.olimex.com/Products/Duino/Shields/SHIELD-EKG-EMG/) and [Rev. B schematic](https://www.olimex.com/Products/Duino/Shields/SHIELD-EKG-EMG/resources/SHIELD-EKG-EMG-REV-B-SCHEMATIC.pdf). It approximates two 0.16 Hz high-pass stages and a third-order 40 Hz low-pass response using a Bessel filter. It applies 2,848× gain, 1.5 V bias, 0–3 V clipping and ideal 10-bit quantization with a 3 V reference. It converts the result back to µV before filtering.

Across 2,126,880 samples, 77 clipped. With a fixed 199.5 µV² threshold, 0.5 s activation delay and immediate shutoff, balanced accuracy changed from 69.755% to 69.727%. LED states differed 1.43% of the time. Quantization alone accounted for a 0.051% disagreement between the analog-only and digitized paths. The replay cannot reproduce unrecorded frequencies above 80 Hz, actual board noise, electrode artifacts introduced by a new setup or component tolerances.

![Power changes and LED disagreements for the simulated analog and ADC stages](images/afe_comparison.png)

### Threshold and timing choices

On the original EEG, leave-one-subject-out testing gave 67.70% balanced accuracy for equal ON and OFF delays and 69.70% for immediate shutoff. We retained immediate shutoff. An exploratory two-second moving average reached 70.36% without additional persistence. The integrated controller uses the exponential power estimate directly.

In simulated acquisition, raising the threshold from 199.5 to 600 µV² improved S001’s balanced accuracy from 80.80% to 98.86%. Across the cohort it fell from 69.73% to 63.24%. At 600 µV² the LED was on during only 28.83% of eyes-closed time on average. This motivated personal calibration.

![S001 at two thresholds with the recording labels and LED state strips](images/thresholds_S001.png)

### Calibration duration

We used the first 1–30 seconds per condition to calculate each subject’s geometric mean threshold. Five seconds scored highest on the remaining data at 78.45%, compared with 69.57% for a fixed 199.5 µV² threshold on the same samples. On the shared segment from 30 seconds onward, five seconds scored 76.50% and ten seconds scored 76.32%. We chose the shorter routine. This comparison included all subjects before introducing a retry rule.

![Calibration length, common evaluation window, threshold distribution and per-subject changes](images/calibration_duration.png)

[Duration sweep results](../results/duration.csv)

### Settling and validation

The [settling study](../pythondev/test_calibration.py) varied the wait before each five-second measurement from zero to five seconds. All settings used the same evaluation interval beginning at second ten. With no validation, balanced accuracy was 78.2% at zero wait and 77.5% at one second. We chose one second to allow a response to each cue. Response time still needs testing.

With that wait, a minimum closed/open ratio of 1.25 accepted 88 subjects and gave 80.47% balanced accuracy among them. A ratio of 1.5 accepted 84 with 80.4% accuracy. We retained 1.25. Only six subjects saw a threshold drop over 10% when the strongest open-eye second was omitted in a sensitivity check. The deployed algorithm should retain all five seconds. High power alone cannot identify a blink.

![Settling time, validation pass counts, power ratios and brief LED events](images/settling.png)

[Settling and validation results](../results/settling.csv)

## Four-class desktop integration

The [C++ runner](../pythondev/eye_pipeline_runner.cpp) processed all 109 recording pairs. It used the first six seconds of each run for settling and calibration, then evaluated every remaining sample for the 88 accepted subjects. This earlier start explains the difference from the settling study. The 21 retries were left unscored. We have no second calibration attempt for these subjects.

The controller agreed with the independent Python reference on all 1,548,160 scored LED decisions. Mean balanced accuracy against the recording labels was 80.73%, with a median of 83.16%. S001’s threshold was 583.49 µV² and its balanced accuracy was 98.86%. Of 406 R01 activations across accepted subjects, 288 lasted at most one second. A short activation may be useful for interaction, but none can be confirmed as a blink from the labels.

![Compiled controller timelines, calibration retries and distribution of balanced accuracy](images/eye_pipeline.png)

[Per-subject results](../results/subjects.csv) · [Reproduce the tests](../pythondev/README.md)

## HERO USB replay — December 18, 2026

The [serial replay](../firmware/README.md) sends simulated ADC codes from the laptop at 160 Hz. The sketch drives the built-in LED and returns its decisions. The display draws the recording label independently of the LED. This run keeps one continuous signal history across the four segments.

Arduino AVR Boards 1.8.6 compiled the Uno sketch using 4,892 bytes of flash and 278 bytes of global SRAM. The desktop adapter tested the same sketch on 109 subjects. It returned 21 retries and 88 successful calibrations, with zero mismatches against the continuous Python reference over 1,548,160 LED decisions. S001 calibrated at 584.12 µV² and the LED was on for 1.38% of R01 control time and 98.42% of R02.

### S001 hardware test

On December 18, 2026, the sketch uploaded successfully to the inventr.io HERO on COM3 (CH340, 115200 baud). The laptop sent simulated 10-bit ADC codes derived from prerecorded Oz data. The board handled filtering, power estimation, calibration and LED control. No electrodes or analog front end were involved.

**The HERO completed all 122 seconds of S001.** The board processed 19,520 samples at 160 Hz. It used one settling second and five measurement seconds per eye state for calibration, leaving 17,600 control samples. The earlier [partial replay](images/S001_hero_replay.png) stopped at 95.35 s. Its input samples and LED states matched the first 15,256 samples of the full run.

#### Hardware versus simulation

We replayed the same continuous sample sequence through the desktop build of the sketch and independently computed power, calibration and LED decisions in Python using SciPy and NumPy. All three kept their filter state across the recording joins. The HERO and desktop sketch both reported 584.119812 µV². The Python reference calculated 584.120643 µV². This small numerical difference changed **zero LED decisions**.

| Replay interval | HERO result | Mismatches vs. desktop C++ | Mismatches vs. Python |
|---|---|---:|---:|
| 0–12 s · Calibration | LED off throughout 1,920 samples | 0 | 0 |
| 12–67 s · R01 | Off for 8,679 of 8,800 samples (98.63%) | 0 | 0 |
| 67–122 s · R02 | On for 8,661 of 8,800 samples (98.42%) | 0 | 0 |

**Balanced accuracy was 98.52%** against the recording labels. All three implementations agreed even during the 121 R01 samples with the LED on and the 139 R02 samples before activation. Calibration samples were excluded from accuracy.

![Complete S001 replay with Python reference power, the calibrated threshold and matching hardware and simulated LED states](images/S001_hero_full.png)

#### LED transitions

The only R01 activation lasted about 0.76 s, from 31.35 to 32.11 s. It coincides with the possible blink near 25 s in the original recording. The inserted six seconds of R02 calibration shift that event forward in replay time. The recording has no individual blink labels.

At 67 s the source switched to R02. The LED turned on 0.87 s later and stayed on through the last sample. These times come from sample indices at 160 Hz. The dotted line marks the recording change and the green lines mark LED transitions.

![Close-ups of the brief R01 activation and the sustained R02 activation](images/S001_hero_transitions.png)

After the last R02 sample at the end of the 122-second replay, the application issued the stop command and reported the output off. The measurements describe firmware-reported states against recording labels. Physical timing and live EEG acquisition still need independent checks.

**Repeat the experiment** using the [PowerShell launch instructions](../README.md#run-s001-on-the-hero). With the sketch installed, connect the HERO by USB, launch `python pythondev/hero_live.py` from EXP-008 in the project environment, choose S001 and the board’s COM port, then press Start. Let the replay reach 122 s for a complete test.

## Before hardware deployment

- [ ] Review electrical safety before connecting electrodes to a person. Verify isolation of the entire system, including laptop USB, chargers, and test equipment. Use simulated inputs for bench testing until the review is complete. See the [Olimex safety warning on page 3](https://www.olimex.com/Products/Duino/Shields/SHIELD-EKG-EMG/resources/SHIELD-EKG-EMG.pdf#page=3).
- [ ] Plan live EEG monitoring on the laptop. Evaluate a wireless data link that keeps the laptop electrically disconnected from the electrode system. Check timestamps and dropped samples with a simulated signal.
