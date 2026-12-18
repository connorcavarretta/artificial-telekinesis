#pragma once

class PowerEstimator{
    public:
        // Calculate lambda coeffecient
        bool initialize(float sampleRate,
                        float tau);

        // Process one input
        float step(float input);

        // Reset states
        void reset();

        // Get current power value
        float getPower();

    private:
        // members
        float lambda = 0.0f;
        float power  = 0.0f;
};
