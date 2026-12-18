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

A controller that switches the LED as soon as power crosses a threshold between the two means would trigger during this eyes-open recording. The next step is to require power to stay above the threshold for a minimum duration. Replay R01 to check that the controller ignores this spike, then replay R02 to measure how quickly it responds to sustained alpha activity. Test several durations across more participants before choosing one, since a longer delay can reduce false triggers but slow intentional control.

The desktop tests verify the power calculation. The control rule, Arduino build, and hardware tests are still pending.

## Before hardware deployment

- [ ] Review electrical safety before connecting electrodes to a person. Verify isolation of the entire system, including laptop USB, chargers, and test equipment. Use simulated inputs for bench testing until the review is complete. See the [Olimex safety warning on page 3](https://www.olimex.com/Products/Duino/Shields/SHIELD-EKG-EMG/resources/SHIELD-EKG-EMG.pdf#page=3).
- [ ] Plan live EEG monitoring on the laptop. Evaluate a wireless data link that keeps the laptop electrically disconnected from the electrode system. Check timestamps and dropped samples with a simulated signal.
