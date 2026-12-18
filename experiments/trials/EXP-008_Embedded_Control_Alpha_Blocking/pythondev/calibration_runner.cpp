#include "EyeCalibration.h"
#include <cassert>
#include <iostream>
#include <limits>

int main() {
    using Phase = EyeCalibration::Phase;
    EyeCalibration c;
    assert(c.step(-1) == Phase::Retry);
    c.reset();
    assert(c.step(std::numeric_limits<float>::quiet_NaN()) == Phase::Retry);
    for (float closed : {124.f, 125.f}) {
        c.reset();
        for (int i = 0; i < 1920; ++i) {
            const Phase s = c.step(i % 960 < 160 ? 9999.f : (i < 960 ? 100.f : closed));
            assert(s == (i < 159 ? Phase::SettleOpen : i < 959 ? Phase::MeasureOpen :
                         i < 1119 ? Phase::SettleClosed : i < 1919 ? Phase::MeasureClosed :
                         closed < 125 ? Phase::Retry : Phase::Ready));
        }
    }
    int pairs;
    if (!(std::cin >> pairs)) return 1;
    std::cout.precision(9);
    while (pairs-- > 0) {
        c.reset();
        for (int i = 0; i < 1920; ++i) {
            float power;
            if (!(std::cin >> power)) return 2;
            c.step(power);
        }
        if (c.phase() != Phase::Ready && c.phase() != Phase::Retry) return 3;
        std::cout << (c.phase() == Phase::Ready) << ' ' << c.threshold() << '\n';
    }
}
