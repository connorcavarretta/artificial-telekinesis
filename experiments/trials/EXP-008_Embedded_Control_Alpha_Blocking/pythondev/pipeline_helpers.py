"""Shared desktop build and EDF helpers for EXP-008."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess

EXP = Path(__file__).resolve().parents[1]
BIN = EXP / "bin"
DEFAULT_EDF = EXP.parents[2] / "eegdata/S001/S001R02.edf"



def build(name, *components):
    BIN.mkdir(exist_ok=True)
    sources = [f"../algorithm/src/{component}.cpp" for component in components]
    sources.append(f"../pythondev/{name}.cpp")
    exe = BIN / (name + (".exe" if os.name == "nt" else ""))
    compiler = shutil.which("g++") or shutil.which("clang++")
    if compiler:
        command = [compiler, "-std=c++11", "-O2", "-I../algorithm/header", *sources, "-o", exe]
    else:
        command = ["cl", "/nologo", "/EHsc", "/O2", "/I../algorithm/header", *sources,
                   f"/Fe:{exe.name}"]
        if not shutil.which("cl"):
            locator = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Visual Studio/Installer/vswhere.exe"
            if not locator.exists():
                raise SystemExit("Install a C++ compiler (MSVC, g++ or clang++).")
            root = subprocess.check_output(
                [locator, "-latest", "-products", "*", "-requires",
                 "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
                text=True).strip()
            setup = Path(root) / "VC/Auxiliary/Build/vcvars64.bat"
            if not setup.exists():
                raise SystemExit("Install Visual Studio Desktop development with C++.")
            # Keep the compiler environment local to this build.
            batch = BIN / f"build_{name}.cmd"
            batch.write_text(f'@echo off\ncall "{setup}" >nul || exit /b 1\n' + " ".join(command) + "\n")
            command = ["cmd.exe", "/d", "/c", batch.name]
    subprocess.run(command, cwd=BIN, check=True)
    return exe


@contextmanager
def open_eeg(path, channel):
    import mne

    with mne.io.read_raw_edf(path, verbose=False) as raw:
        names = {name.rstrip(".").lower(): name for name in raw.ch_names}
        key = channel.rstrip(".").lower()
        if key not in names:
            raise SystemExit(f"Unknown channel {channel}. Available: {', '.join(raw.ch_names)}")
        yield raw, names[key]
