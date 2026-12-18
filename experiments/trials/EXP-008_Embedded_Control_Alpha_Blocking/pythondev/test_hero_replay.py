"""Exercise the sketch's serial protocol without writing to a USB device."""
import numpy as np
from scipy.signal import butter, sosfilt

from hero_stream import BLOCK, COMPONENTS, FS, PREFIX, Replay, build, frame, link, prepare, response, stream
from test_power_estimator import estimate_power
from calibrate_eye_thresholds import decide


def main():
    exe = build("hero_preview", *COMPONENTS)
    d = prepare("S001")
    assert [d.label(i) for i in [0,160,960,1120,1920,d.open_end]] == [
        ("Settle", False), ("Calibrate", False), ("Settle", True),
        ("Calibrate", True), ("Control", False), ("Control", True)]
    rows = list(stream(d, exe=exe, fast=True))
    assert len(rows)*BLOCK == len(d.codes)
    assert all(s == b"K" and not mask for _,mask,_,s in rows[:239])
    assert all(s == b"A" for _,_,_,s in rows[239:])
    leds = np.unpackbits(np.array([r[1] for r in rows], dtype=np.uint8), bitorder="little")
    power = estimate_power(sosfilt(butter(1, [8,13], fs=FS, btype="bandpass", output="sos"), d.uv), FS, .5)
    expected = np.sqrt(power[FS:PREFIX].mean()*power[PREFIX+FS:2*PREFIX].mean())
    np.testing.assert_allclose(rows[-1][2], expected, rtol=1e-4)
    np.testing.assert_array_equal(leds[2*PREFIX:], decide(power[2*PREFIX:], expected))
    print("Threshold", rows[-1][2], "R01/R02 LED ON", leds[2*PREFIX:d.open_end].mean(),
          leds[d.open_end:].mean())
    flat = Replay("flat", np.full(2*PREFIX, 512, dtype="<u2"), 2*PREFIX)
    assert list(stream(flat, exe=exe, fast=True))[-1][-1] == b"R"
    with link(None, exe) as (reader, writer):
        def exchange(raw, seq=0):
            writer.write(raw)
            writer.flush()
            return response(reader, seq)[0]

        corrupt = bytearray(frame(b"D"))
        corrupt[4] ^= 1
        for raw, seq in [(corrupt, 0), (frame(b"D", 2), 2), (frame(b"D", 0, b"\xff"*16), 0)]:
            assert exchange(frame(b"C")) == b"C"
            try:
                exchange(raw, seq)
            except IOError as exc:
                assert "rejected" in str(exc)
            else:
                raise AssertionError("Invalid frame accepted")
        assert exchange(frame(b"S")) == b"S"
    print("PASS: continuous replay, reference LED trace, retry, CRC, sequence, range, stop")


if __name__ == "__main__":
    main()
