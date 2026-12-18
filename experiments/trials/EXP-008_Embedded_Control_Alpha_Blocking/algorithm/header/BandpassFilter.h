#pragma once

class BandpassFilter{
    public:
        // Calculate filter coeffecients
        bool initialize(float sampleRate,
                        float lowCutoff,
                        float highCutoff);
        
        // Process one input at a time
        float step(float input);

        // Reset states
        void reset();

    private:
        // Numerator coeffecients
        float b0 = 0.0f;
        float b1 = 0.0f;
        float b2 = 0.0f;

        // Denominator coeffecients
        float a1 = 0.0f;
        float a2 = 0.0f;

        // Internal states
        float s1 = 0.0f;
        float s2 = 0.0f;
};