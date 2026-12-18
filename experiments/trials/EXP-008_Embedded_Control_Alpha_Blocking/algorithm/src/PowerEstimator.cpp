#include "PowerEstimator.h"
#include <cmath>

bool PowerEstimator::initialize(float sampleRate,
                                float tau)
{   
    // Validate input
    if(!(sampleRate > 0.0 &&
         tau        > 0.0))
    {
        return false;
    };

    // Calculate lambda
    lambda = 1.0f - std::exp(-1.0f/(sampleRate*tau));

    reset();

    return true;
};

float PowerEstimator::step(float input)
{
    // Implement the following Difference equation:
    // P[n] = P[n-1] + lambda(x^2 - P[n-1])
    
    power = power + lambda*(input*input - power);

    return power;
}

void PowerEstimator::reset()
{
    power   = 0.0f;
}

float PowerEstimator::getPower()
{
    return power;
}