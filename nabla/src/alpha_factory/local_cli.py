"""Nabla entry point for the local evolution distribution."""
import argparse
from pathlib import Path
import subprocess
import sys


def run(argv):
    runner = Path(__file__).resolve().parents[3] / "scripts/run_local_evolution.py"
    return subprocess.call([sys.executable, "-X", "utf8", str(runner), *argv])


def main():
    if sys.argv[1:2] == ["evo-local"]:
        return run(sys.argv[2:])
    parser = argparse.ArgumentParser(description="Nabla local alpha evolution")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("evo-local", help="Run local alpha evolution")
    from alpha_factory.evo import commands
    commands.register(sub)
    return commands.run(parser.parse_args())
