#pragma once
#include <stdint.h>

// Feed PowerEstimator::step outputs at 160 Hz. Cue eyes open at reset()
// and eyes closed when phase() first changes to SettleClosed.
class EyeCalibration {
public:
    enum class Phase { SettleOpen, MeasureOpen, SettleClosed, MeasureClosed, Ready, Retry };
    void reset() { *this = EyeCalibration(); }
    Phase step(float power);
    Phase phase() const { return state; }
    // Only usable in Ready. Retry requires a new reset and both phases.
    float threshold() const { return target; }

private:
    static constexpr uint16_t rate = 160;
    static constexpr uint16_t samples = 5 * rate;
    Phase state = Phase::SettleOpen;
    uint16_t count = 0;
    float sum = 0;
    float openMean = 0;
    float target = 0;
};
