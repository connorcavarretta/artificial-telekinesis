"""Prepare a labeled, continuous Oz replay and stream it to HERO or the native sketch."""
from contextlib import contextmanager
from dataclasses import dataclass
import struct
import subprocess
import time

import numpy as np
import serial

from pipeline_helpers import build, open_eeg
from simulate_olimex_hero import acquire, ROOT, FS

BLOCK = 8
PREFIX = 6 * FS
COMPONENTS = ("BandpassFilter", "PowerEstimator", "EyeCalibration", "EyeController")


def subjects():
    return sorted(p.name for p in ROOT.glob("S[0-9][0-9][0-9]")
                  if all((p / f"{p.name}R0{i}.edf").exists() for i in (1, 2)))


@dataclass
class Replay:
    subject: str
    codes: np.ndarray
    open_end: int

    def label(self, index):
        if index < 2 * PREFIX:
            return ("Settle" if index % PREFIX < FS else "Calibrate", index >= PREFIX)
        return "Control", index >= self.open_end

    @property
    def uv(self):
        return (self.codes.astype(float) - 512) * (3e6 / (1024 * 2848))


def prepare(subject):
    if subject not in subjects():
        raise ValueError("Choose a subject with both R01 and R02 recordings.")
    pair = []
    for run in ("R01", "R02"):
        with open_eeg(ROOT / subject / f"{subject}{run}.edf", "Oz") as (raw, ch):
            if raw.info["sfreq"] != FS or raw.n_times <= PREFIX or raw.n_times % BLOCK:
                raise ValueError("Expected complete 160 Hz baseline recordings.")
            x = raw.get_data(picks=[ch], units="uV")[0]
        if not np.isfinite(x).all():
            raise ValueError("Nonfinite recording data")
        # Recover the exact 10-bit codes of the existing AFE model.
        adc = acquire(x, 2848, 3)[1]
        pair.append(np.rint(adc * (1024 * 2848 / 3e6) + 512).astype("<u2"))
    a, b = pair
    return Replay(subject, np.concatenate([a[:PREFIX], b[:PREFIX], a[PREFIX:], b[PREFIX:]]),
                  PREFIX + len(a))


def crc(data):
    value = 0
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = ((value << 1) ^ (7 if value & 128 else 0)) & 255
    return value


def frame(command, seq=0, codes=bytes(16)):
    raw = struct.pack("<BcH", 0xA5, command, seq) + codes
    if len(raw) != 20:
        raise ValueError("Incorrect frame length")
    return raw + bytes([crc(raw)])


def response(reader, seq):
    data = reader.read(10)
    if len(data) != 10:
        raise IOError("HERO did not answer. Check the port, firmware and USB cable.")
    sync, status, number, mask, threshold, check = struct.unpack("<BcHBfB", data)
    if sync != 0x5A or number != seq or crc(data[:-1]) != check:
        raise IOError("Bad response sequence or CRC. Restart replay.")
    if status == b"L":
        raise IOError("Serial stream stalled. Close other serial apps and restart.")
    if status == b"E":
        raise IOError("Board rejected a packet. Restart replay.")
    return status, mask, threshold


@contextmanager
def link(port, exe=None):
    if port:
        with serial.Serial(port, 115200, timeout=2, write_timeout=1) as usb:
            time.sleep(2)  # Uno bootloader reset on port open
            usb.reset_input_buffer()
            yield usb, usb
    else:
        exe = exe or build("hero_preview", *COMPONENTS)
        with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            try:
                yield proc.stdout, proc.stdin
            finally:
                proc.stdin.close()


def stream(replay, port=None, exe=None, fast=False, cancel=None):
    """Yield acknowledged (first sample, LED bitmap, threshold, status) frames."""
    if port and fast:
        raise ValueError("Accelerated playback is preview-only")
    with link(port, exe) as (reader, writer):
        def send(packet):
            writer.write(packet)
            writer.flush()

        try:
            if cancel and cancel.is_set():
                return
            send(frame(b"C"))
            if response(reader, 0)[0] != b"C":
                raise IOError("Missing calibration acknowledgement")
            count = len(replay.codes) // BLOCK
            sent = 0
            start = time.monotonic()
            for seq in range(count):
                if cancel and cancel.is_set():
                    return
                # Three frames maximum, 63 bytes including the currently processed frame.
                while sent < min(count, seq+3):
                    chunk = replay.codes[sent*BLOCK:(sent+1)*BLOCK]
                    send(frame(b"D", sent, chunk.astype("<u2", copy=False).tobytes()))
                    sent += 1
                status, mask, threshold = response(reader, seq)
                if status not in (b"K", b"A", b"R"):
                    raise IOError("Unexpected firmware status")
                if not port and not fast:
                    time.sleep(max(0, start + (seq+1)*BLOCK/FS - time.monotonic()))
                yield seq*BLOCK, mask, threshold, status
                if status == b"R":
                    return
        finally:
            if not port or writer.is_open:
                send(frame(b"S"))
                # Allow queued frames and STOP to reach the board before closing USB.
                if port:
                    time.sleep(.18)
