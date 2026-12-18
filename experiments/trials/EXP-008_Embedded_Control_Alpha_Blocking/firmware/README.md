# HERO USB replay

Run the four algorithms on an Uno-compatible HERO using prerecorded Oz samples. The laptop replaces the electrodes and front end. Use only the board, its built-in LED and a USB data cable. Keep electrodes and body-connected equipment disconnected. The [electrical safety review](../docs/progress.md#before-hardware-deployment) is still open.

## Start here

Use a PowerShell terminal in EXP-008 with the repository virtual environment active. Install the [repository dependencies](../../../../requirements.txt) with `python -m pip install -r ../../../requirements.txt`. The program looks for `eegdata/S001/S001R01.edf` and `S001R02.edf` under the repository root and lists subjects with both recordings.

1. Install Arduino AVR Boards and Arduino CLI or use the CLI bundled with Arduino IDE 2 on Windows. The default board profile is `arduino:avr:uno` for the classic ATmega328P HERO. Check the board revision before uploading.
2. Connect USB. Run `python -m serial.tools.list_ports -v` to identify the board. Close Serial Monitor and any program holding its port.
3. Run the following, replacing COM5 with the actual port. **Upload replaces the current sketch.** Run the first command without `--upload COM5` for a compile-only check.

```powershell
python pythondev/build_hero.py --upload COM5
python pythondev/hero_live.py
```

4. Select S001 for a first trial. Select the HERO port under Connection and press Start. Refresh lists newly connected ports and returns the selector to Desktop preview. Stop ends the run. Starting again requests fresh calibration.

For a laptop-only check, launch `python pythondev/hero_live.py`, leave Desktop preview selected and press Start. This compiles the same sketch against a small desktop adapter with virtual timing. It requires MSVC, g++ or clang++. Run `python pythondev/test_hero_replay.py` for an accelerated protocol and numerical check.

The [build script](../pythondev/build_hero.py) copies the [sketch](HeroReplay/HeroReplay.ino) and current project sources into `bin/HeroReplay/`. Compiled files are under `bin/hero_build/`. To use the IDE, open the generated sketch after staging. Make edits in the original source files because staging overwrites copies.

## What the display means

The eyes show the EDF recording condition, not a measured eye movement. The waveform is the reconstructed input in µV. Each green strip marks LED-on samples acknowledged by the controller. The LED indicator shows the latest acknowledged state. Desktop preview simulates this output. No eye labels or expected LED states are sent to the board.

| Time for S001 | Source interval | Operation |
|---|---|---|
| 0–1 s | R01 0–1 s | Settle open |
| 1–6 s | R01 1–6 s | Measure open for 800 samples |
| 6–7 s | R02 0–1 s | Settle closed |
| 7–12 s | R02 1–6 s | Measure closed for 800 samples |
| 12–67 s | R01 6 s to end | Control, target off |
| 67–122 s | R02 6 s to end | Control, target on |

The loader uses the actual recording lengths. Every sample appears once. Python models the nominal Olimex chain separately for each EDF and sends 10-bit ADC codes. The sketch carries the digital filter and estimator state across joins. The previous [desktop integration test](../pythondev/test_eye_pipeline.py) kept separate recording histories, so its thresholds can differ.

The LED remains off until calibration succeeds. The board requires closed mean power ≥1.25 times the open mean and uses the geometric mean threshold. A failed calibration ends the replay. Replaying identical samples produces the same outcome, so choose another subject to try a different calibration. During control the LED activates after 80 consecutive samples at or above threshold and turns off immediately below it. Brief activations are retained.

## Wire format

[Python transport](../pythondev/hero_stream.py) uses 115200 baud, 8 data bits, no parity, one stop bit. All multibyte fields are little-endian. Opening the port allows two seconds for bootloader reset. A frame ends with CRC-8 polynomial 0x07, initial value zero, no reflection or final XOR, computed over all preceding bytes.

- Request, 21 bytes: `A5 | ASCII command | uint16 sequence | 8 × uint16 ADC | CRC`. Send C to reset and start calibration, then D frames numbered from zero, then S to stop. Command payloads are zero-filled.
- Reply, 10 bytes: `5A | ASCII status | echoed sequence | LED mask | float32 threshold | CRC`. The low bit represents the earliest sample. C and S acknowledge commands. K means calibrating, A ready, R retry, E invalid request and L timing overrun.
- Eight samples span 50 ms. The host pipelines up to three frames. The sketch schedules samples every 6,250 µs and acknowledges each block. Bad frames, sequence errors, a missed sample interval or a 500 ms receive timeout stop playback and switch off the LED. Restart after errors. The sketch uses a software timeout, not a hardware watchdog.

The preview checks packet handling and signal processing. USB buffering, physical LED timing and the actual board still need bench verification.
