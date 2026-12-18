# Artificial Telekinesis

This project explores how an embedded device can turn EEG signals into commands for physical systems.

## Experiments

- [Preliminary experiments](experiments/preliminary/README.md) document the evidence for alpha blocking.
- [Embedded control trials](experiments/trials/README.md) test whether changes in alpha power can control an LED. [EXP-008](experiments/trials/EXP-008_Embedded_Control_Alpha_Blocking/README.md) has completed desktop replay across 109 subjects. The [USB replay firmware and display](experiments/trials/EXP-008_Embedded_Control_Alpha_Blocking/firmware/README.md) completed the full 122-second S001 hardware test. All 17,600 LED decisions matched both simulations. Electrical safety evaluation remains open.

### Dataset
This project uses the EEG Motor Movement/Imagery Dataset (EEGMMIDB), provided by PhysioNet and collected using the BCI2000 system.

See the [PhysioNet dataset](https://physionet.org/content/eegmmidb/1.0.0/), [recording guide](docs/dataset.md), and [visualization guide](docs/visualization.md).
