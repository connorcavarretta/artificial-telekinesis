# EXP-008 progress

## Bandpass filter — December 17, 2026

EXP-001 found that S001’s mean occipital alpha power fell by 92.76% when the participant opened their eyes. The first step toward using that change to control an LED was to isolate the alpha band in the incoming EEG signal.

The [C++ bandpass filter](algorithm/src/BandpassFilter.cpp) processes one sample at a time so it can work with a live EEG stream. The source and [header](algorithm/header/BandpassFilter.h) are ready to compile. The [Python test script](pythondev/test_bandpass_filter.py) compiled the filter on a desktop and ran two tests at 160 samples per second with an 8–13 Hz passband. **Both tests passed.**

### Synthetic signal

The input combined three equal-amplitude sine waves. The filter retained 99.63% of the 10 Hz amplitude, 4.91% at 1 Hz, and 37.08% at 18 Hz. The 10 Hz component passed almost unchanged, while some activity above the alpha band remained.

![Input and filtered waveforms, amplitude retained at each test frequency, and frequency spectra](images/bandpass_synthetic.png)

### Prerecorded EEG

The test fed the Oz channel from PhysioNet recording S001R02 through the compiled filter and an independently designed SciPy Butterworth filter. The two outputs closely matched across the recording, with a root mean square difference of 0.0000408 µV.

![C++ and SciPy outputs for S001R02 at Oz, their difference over time, and the input and output spectra](images/bandpass_dataset.png)

The next step is to measure alpha power in the filtered signal and test whether it distinguishes eyes-open from eyes-closed recordings. Arduino compilation and hardware testing are still pending.
