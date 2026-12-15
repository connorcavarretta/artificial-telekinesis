# EXP-008: Embedded Control with Alpha Blocking

## Background
The results of EXP-001 shows that there is a measureable and significant difference in the occipital alpha power when eyes are open versus closed. Specifically, S001 showed 92.76% less mean occipital alpha power with eyes open. This indicates that an embedded solution can be developed to implement binary control of a physical system through analytical means.

## Objective 
- Develop an algorithm that identifies whether the eyes or closed or open based on EEG measurements.
- Test algorithm with prerecorded data from PhysioNet dataset.
- Implement algorithm onto an embedded device and control the state of an LED with real-time EEG data.

## Parts Required
- EEG Electrodes
- EEG preprocessing Board
- Arduino
- Breadboard and standard lab supplies

## Tasklist
- [ ] Build initial filtering pipeline.
- [ ] Develop algorithm to measure the alpha power from EEG data.
- [ ] Test algorithm with dataset.
- [ ] Build embedded code for deployment onto arduino.
- [ ] Test circuit with deployed solution and document results.