#include "BandpassFilter.h"
#include <math.h>

bool BandpassFilter::initialize(float sampleRate,
                           float lowCutoff,
                           float highCutoff)
{
    constexpr float pi = 3.14159265358979323846f;

    // Validate input parameters
    if(!(sampleRate > 0.0f &&
         lowCutoff < highCutoff &&
         highCutoff < sampleRate * 0.5f))
    {
        return false;
    }

    // Frequency prewarping
    const float w1 = tanf(pi * lowCutoff / sampleRate);
    const float w2 = tanf(pi * highCutoff / sampleRate);

    // Bandwidth and squared center frequency
    const float bandwidth = w2 - w1;
    const float w0Squared = w1 * w2;

    // Normalization
    const float norm =
        1.0f / (1.0f + bandwidth + w0Squared);

    // Numerator coefficients
    b0 = bandwidth * norm;
    b1 = 0.0f;
    b2 = -bandwidth * norm;

    // Denominator coefficients
    a1 = 2.0f * (w0Squared - 1.0f) * norm;
    a2 = (1.0f - bandwidth + w0Squared) * norm;

    reset();

    return true;    
}

float BandpassFilter::step(float input)
{
    // Calculate filter output
    const float output = b0 * input + s1;

    // Update internal states
    s1 = b1 * input - a1 * output + s2;
    s2 = b2 * input - a2 * output;

    return output;
}

void BandpassFilter::reset()
{
    s1 = 0.0f;
    s2 = 0.0f;
}
                           
