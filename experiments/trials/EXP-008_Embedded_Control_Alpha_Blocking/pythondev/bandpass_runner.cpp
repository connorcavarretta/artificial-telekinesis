#include "BandpassFilter.h"
#include <iostream>
#include <limits>

// Host-only adapter. Read configuration, then one continuous stream of samples.
int main() {
    float rate, low, high, sample;
    BandpassFilter filter;
    if (!(std::cin >> rate >> low >> high) || !filter.initialize(rate, low, high)) {
        std::cerr << "Invalid filter configuration\n";
        return 1;
    }
    std::cout.precision(std::numeric_limits<float>::max_digits10);
    while (std::cin >> sample)
        std::cout << filter.step(sample) << '\n';
    return std::cin.eof() ? 0 : 2;
}
