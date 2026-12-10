"""Run a skill command with the Python and source of its paired evolution engine."""
import os
from pathlib import Path
import shutil
import subprocess
import sys


def engine_root(nabla):
    override = os.environ.get("NABLA_EVOLVE_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    if (nabla.parent / "scripts/evolution_prompt_builder.py").is_file() or (nabla.parent / "scripts/stage_finale.py").is_file():
        return nabla.parent
    if shutil.which("git"):
        config = subprocess.run(
            ["git", "-C", str(nabla), "config", "--local", "--get", "nabla.evolveAlphaRoot"],
            capture_output=True, text=True,
        )
        if config.returncode == 0 and config.stdout.strip():
            return (nabla / Path(config.stdout.strip()).expanduser()).resolve()
    return nabla.parent / "evolve_alpha"


def invoke(nabla, script, *args):
    root = engine_root(nabla)
    command = root / "scripts" / script
    if not command.is_file():
        sys.exit(f"Missing {command}. Set NABLA_EVOLVE_ROOT to the matching evolve_alpha checkout.")
    venv = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return subprocess.call([str(venv) if venv.is_file() else sys.executable, "-X", "utf8", str(command), *args])
