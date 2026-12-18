// Compile the actual sketch on desktop. stdin/stdout stand in for USB UART.
// The preview host paces the frames. A virtual clock avoids Windows sleep jitter.
#include <cstdint>
#include <cstdio>
#include <cstring>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

const int LED_BUILTIN = 13, OUTPUT = 1, HIGH = 1, LOW = 0;
void digitalWrite(int, int) {}
void pinMode(int, int) {}
uint32_t micros() { static uint32_t t = 0; return t += 25; }
uint32_t millis() { return 0; }
struct DesktopSerial {
    void begin(int) {}
    int available() { return 1; }
    int read() { return getchar(); }
    void write(uint8_t* data, size_t n) { fwrite(data, 1, n, stdout); fflush(stdout); }
} Serial;
#include "../firmware/HeroReplay/HeroReplay.ino"

int main() {
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    setup();
    while (!feof(stdin)) loop();
}
