#include "EyeController.h"
#include <algorithm>

bool EyeController::initialize(float sampleRate,
                               float thresholdInput,
                               float persistenceTime)
{
    // Validate input
    if(!(sampleRate      > 0.0f &&
         thresholdInput  > 0.0f &&
         persistenceTime > 0.0f))
    {
        return false;
    }

    // Store threshold
    threshold = thresholdInput;

    // Calculate persistence samples
    persistenceSamples = static_cast<int>(sampleRate * persistenceTime);

    // Reset states
    reset();
    
    return true;
}

bool EyeController::step(float power)
{
    if(power >= threshold)
    {
        // Check if duration exceeds persistance requirement
        consecutiveSamples = std::min(consecutiveSamples + 1, persistenceSamples);

        if(consecutiveSamples == persistenceSamples)
        {
            outputState = true;
        }
        else
        {
            outputState = false;
        }

    }
    else
    {
        consecutiveSamples = 0;
        outputState        = false;
    }

    return outputState;
}

void EyeController::reset()
{
    consecutiveSamples = 0;
    outputState        = false;
}

bool EyeController::getState() const
{
    return outputState;
}