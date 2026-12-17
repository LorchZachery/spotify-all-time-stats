import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCRIPTS = os.path.join(ROOT, "skills", "spotify-all-time-stats", "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run(script, *args, check=True):
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True)
    if check and p.returncode != 0:
        raise AssertionError(f"{script} {args} exited {p.returncode}: {p.stderr}")
    return p


def run_json(script, *args):
    return json.loads(run(script, *args, "--json").stdout)
