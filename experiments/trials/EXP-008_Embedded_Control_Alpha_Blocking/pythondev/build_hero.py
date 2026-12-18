"""Stage the sketch with the project's actual C++ sources, compile, optionally upload."""
import argparse
from pathlib import Path
import shutil
import subprocess

from pipeline_helpers import BIN, EXP


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upload", metavar="PORT", help="Replace firmware on the selected board")
    parser.add_argument("--fqbn", default="arduino:avr:uno")
    args = parser.parse_args()
    bundled = Path.home() / "AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe"
    cli = shutil.which("arduino-cli") or bundled
    if not Path(cli).exists():
        parser.error("Install Arduino CLI or Arduino IDE 2 and the Arduino AVR Boards core.")
    sketch = BIN / "HeroReplay"
    sketch.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(EXP/"firmware/HeroReplay/HeroReplay.ino", sketch/"HeroReplay.ino")
    for name in ("BandpassFilter", "PowerEstimator", "EyeCalibration", "EyeController"):
        for subdir, ext in (("header", ".h"), ("src", ".cpp")):
            shutil.copyfile(EXP/"algorithm"/subdir/(name+ext), sketch/(name+ext))
    build = BIN / "hero_build"
    command = [cli, "compile", "--fqbn", args.fqbn, "--build-path", build]
    if args.upload:
        command.extend(["--upload", "--port", args.upload])
    subprocess.run([*command, sketch], check=True)


if __name__ == "__main__":
    main()
