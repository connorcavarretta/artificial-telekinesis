#include "BandpassFilter.h"
#include "PowerEstimator.h"
#include <iostream>
#include <limits>

int main() {
    BandpassFilter filter;
    PowerEstimator estimator;
    float rate, low, high, tau;
    if (!(std::cin >> rate >> low >> high >> tau) ||
        !filter.initialize(rate, low, high) || !estimator.initialize(rate, tau)) {
        std::cerr << "Invalid pipeline configuration\n";
        return 1;
    }

    // Keep both states alive across all blocks of the recording.
    std::cout.precision(std::numeric_limits<float>::max_digits10);
    int count;
    while (std::cin >> count) {
        for (int i = 0; i < count; ++i) {
            float sample;
            if (!(std::cin >> sample)) return 2;
            const float filtered = filter.step(sample);
            std::cout << filtered << ' ' << estimator.step(filtered) << '\n';
        }
        std::cout.flush();
    }
    return std::cin.eof() ? 0 : 2;
}
