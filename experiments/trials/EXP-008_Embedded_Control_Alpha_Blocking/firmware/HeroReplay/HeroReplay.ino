// Laptop replay only. No analog input, electrodes or shield required.
#include "BandpassFilter.h"
#include "PowerEstimator.h"
#include "EyeCalibration.h"
#include "EyeController.h"

BandpassFilter band;
PowerEstimator estimator;
EyeCalibration calibration;
EyeController controller;

const uint8_t FRAME = 21;
uint8_t packet[FRAME], used = 0;
bool running = false;
uint16_t expected = 0;
uint32_t due = 0, lastByte = 0;

uint8_t checksum(const uint8_t* data, uint8_t n) {
    uint8_t crc = 0;
    while (n--) {
        crc ^= *data++;
        for (uint8_t i = 0; i < 8; ++i)
            crc = (crc & 128) ? (crc << 1) ^ 7 : crc << 1;
    }
    return crc;
}

void stopReplay() {
    running = false;
    digitalWrite(LED_BUILTIN, LOW);
}

void reply(char status, uint8_t leds) {
    // Echo sequence, then eight LED bits and a little-endian float threshold.
    uint8_t out[10] = {0x5A, uint8_t(status), packet[2], packet[3], leds};
    float threshold = calibration.threshold();
    memcpy(out + 5, &threshold, 4);
    out[9] = checksum(out, 9);
    Serial.write(out, sizeof(out));
}

void handlePacket() {
    const uint16_t seq = packet[2] | (uint16_t(packet[3]) << 8);
    if (checksum(packet, FRAME - 1) != packet[FRAME - 1]) {
        stopReplay();
        reply('E', 0);
        return;
    }
    if (packet[1] == 'S') {
        stopReplay();
        reply('S', 0);
        return;
    }
    if (packet[1] == 'C') {
        stopReplay();
        calibration.reset();
        controller.reset();
        expected = 0;
        running = band.initialize(160, 8, 13) && estimator.initialize(160, .5f);
        reply(running ? 'C' : 'E', 0);
        return;
    }
    if (!running || packet[1] != 'D' || seq != expected) {
        stopReplay();
        reply('E', 0);
        return;
    }
    for (uint8_t i = 5; i < 20; i += 2) {
        if (packet[i] > 3) {
            stopReplay();
            reply('E', 0);
            return;
        }
    }
    if (!expected) due = micros();
    ++expected;
    uint8_t mask = 0;
    using Phase = EyeCalibration::Phase;
    for (uint8_t i = 0; i < 8; ++i) {
        while (int32_t(micros() - due) < 0) {}
        if (int32_t(micros() - due) >= 6250) {
            stopReplay();
            reply('L', 0);
            return;
        }
        due += 6250;
        uint16_t code = packet[4+2*i] | (uint16_t(packet[5+2*i]) << 8);
        float uv = (float(code) - 512.0f) * (3000000.0f / (1024.0f * 2848.0f));
        float power = estimator.step(band.step(uv));
        bool led = false;
        if (calibration.phase() == Phase::Ready) {
            led = controller.step(power);
        } else {
            Phase phase = calibration.step(power);
            if (phase == Phase::Retry) {
                stopReplay();
                reply('R', 0);
                return;
            }
            if (phase == Phase::Ready && !controller.initialize(160, calibration.threshold(), .5f)) {
                stopReplay();
                reply('E', 0);
                return;
            }
        }
        digitalWrite(LED_BUILTIN, led ? HIGH : LOW);
        if (led) mask |= 1 << i;
    }
    reply(calibration.phase() == Phase::Ready ? 'A' : 'K', mask);
}

void setup() {
    pinMode(LED_BUILTIN, OUTPUT);
    stopReplay();
    Serial.begin(115200);
}

void loop() {
    if ((running || used) && uint32_t(millis() - lastByte) > 500) {
        stopReplay();
        used = 0;
    }
    if (Serial.available()) {
        uint8_t b = Serial.read();
        lastByte = millis();
        if (!used && b != 0xA5) return;
        packet[used++] = b;
        if (used == FRAME) {
            used = 0;
            handlePacket();
        }
    }
}
