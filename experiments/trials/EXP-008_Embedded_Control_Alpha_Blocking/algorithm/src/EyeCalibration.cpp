#include "EyeCalibration.h"
#include <math.h>

EyeCalibration::Phase EyeCalibration::step(float power) {
    if (state == Phase::Ready || state == Phase::Retry) return state;
    if (!isfinite(power) || power < 0) return state = Phase::Retry;
    if (state == Phase::SettleOpen || state == Phase::SettleClosed) {
        if (++count == rate) {
            count = 0;
            state = state == Phase::SettleOpen ? Phase::MeasureOpen : Phase::MeasureClosed;
        }
        return state;
    }
    sum += power;
    if (++count < samples) return state;
    const float mean = sum / samples;
    count = 0;
    sum = 0;
    if (!isfinite(mean) || mean <= 0) return state = Phase::Retry;
    if (state == Phase::MeasureOpen) {
        openMean = mean;
        return state = Phase::SettleClosed;
    }
    if (mean < 1.25f * openMean) return state = Phase::Retry;
    target = sqrtf(openMean) * sqrtf(mean);
    return state = Phase::Ready;
}
