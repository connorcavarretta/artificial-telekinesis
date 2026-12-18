#pragma once

class EyeController{
    public:
        bool initialize(float sampleRate,
                        float thresholdInput,
                        float persistenceTime);

        bool step(float power);

        void reset();

        bool getState() const;

    private:
        float threshold          = 0.0f;
        int   persistenceSamples = 0;
        int   consecutiveSamples = 0;
        bool  outputState        = false; 
};