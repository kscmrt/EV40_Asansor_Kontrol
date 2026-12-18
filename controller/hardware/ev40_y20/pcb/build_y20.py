"""Verify the saved Y20-B board. --rebuild replays the reviewed session in a copy."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

source = Path(__file__).resolve().parent
kicad = Path(os.getenv("KICAD_BIN", "C:/Program Files/KiCad/10.0/bin"))
options = argparse.ArgumentParser()
options.add_argument("--rebuild", action="store_true",
                     help="Build under a new temporary directory without replacing the reviewed PCB")
args = options.parse_args()
work = source


def run(*cmd):
    print(*cmd, flush=True)
    subprocess.run(cmd, cwd=work, check=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def script(name):
    run(kicad / "python.exe", name + ".py")


if args.rebuild:
    ses = source / "out/ev40_kart.ses"
    if hashlib.sha256(ses.read_bytes()).hexdigest() != "be83971953239dc830c8009e9b9323d302131639eca9e2b49cd7602ac81d7be6":
        raise SystemExit("Unreviewed routing session. Check local fanout before applying refine.py.")
    root = Path(tempfile.mkdtemp(prefix="ev40-y20-"))
    work = root / "pcb"
    print("Replay:", work, flush=True)
    shutil.copy2(source.parent / "netlist.py", root)
    shutil.copytree(source, work, ignore=shutil.ignore_patterns(
        "out", "__pycache__", "*.kicad_pcb", "*.kicad_prl", "*.lck"))
    (work / "out").mkdir()
    shutil.copy2(ses, work / "out")
    for step in ("pi_model","dcdc_footprint","build_pcb","finish_pcb","silk_fix","refine","legend"):
        script(step)
run(kicad/"kicad-cli.exe", "pcb", "drc", "--format", "json", "--severity-all",
    "--units", "mm", "-o", "out/drc.json", "ev40_kart.kicad_pcb")
script("pwm_audit")
script("verify_pcb")
