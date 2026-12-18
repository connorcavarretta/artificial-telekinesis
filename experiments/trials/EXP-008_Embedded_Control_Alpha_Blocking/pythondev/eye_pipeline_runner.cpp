#include "BandpassFilter.h"
#include "PowerEstimator.h"
#include "EyeCalibration.h"
#include "EyeController.h"
#include <iostream>
#include <vector>

int main() {
    using Phase = EyeCalibration::Phase;
    EyeCalibration calibration;
    BandpassFilter filters[2];
    PowerEstimator estimators[2];
    const int prefix = 6 * 160;
    std::vector<float> runs[2];
    // Independent recordings keep independent signal histories across calibration.
    for (int k = 0; k < 2; ++k) {
        int n;
        if (!(std::cin >> n) || n <= prefix || !filters[k].initialize(160, 8, 13)
            || !estimators[k].initialize(160, .5f)) return 1;
        runs[k].resize(n);
        for (auto& x : runs[k]) if (!(std::cin >> x)) return 2;
        for (int i = 0; i < prefix; ++i)
            calibration.step(estimators[k].step(filters[k].step(runs[k][i])));
    }
    if (calibration.phase() == Phase::Retry) {
        std::cout << "retry\n";
        return 0;
    }
    if (calibration.phase() != Phase::Ready) return 3;
    std::cout.precision(9);
    std::cout << calibration.threshold() << '\n';
    EyeController controller;
    for (int k = 0; k < 2; ++k) {
        if (!controller.initialize(160, calibration.threshold(), .5f)) return 4;
        for (size_t i = prefix; i < runs[k].size(); ++i) {
            float power = estimators[k].step(filters[k].step(runs[k][i]));
            bool on = controller.step(power);
            if (on != controller.getState()) return 5;
            std::cout << (on ? '1' : '0');
        }
        std::cout << '\n';
    }
}
