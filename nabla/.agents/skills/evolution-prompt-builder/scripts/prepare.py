"""Prepare the pre-start mutation prompt with the paired evolve_alpha checkout."""
import os
from pathlib import Path
import shutil
import subprocess
import sys


def engine_root(nabla):
    override = os.environ.get("NABLA_EVOLVE_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    if (nabla.parent / "scripts/evolution_prompt_builder.py").is_file():
        return nabla.parent
    if shutil.which("git"):
        config = subprocess.run(
            ["git", "-C", str(nabla), "config", "--local", "--get", "nabla.evolveAlphaRoot"],
            capture_output=True, text=True,
        )
        if config.returncode == 0 and config.stdout.strip():
            return (nabla / Path(config.stdout.strip()).expanduser()).resolve()
    return nabla.parent / "evolve_alpha"


if __name__ == "__main__":
    root = engine_root(Path(__file__).resolve().parents[4])
    builder = root / "scripts/evolution_prompt_builder.py"
    if not builder.is_file():
        sys.exit(f"Builder missing at {builder}. Set NABLA_EVOLVE_ROOT to your evolve_alpha checkout.")
    env_python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python = str(env_python) if env_python.is_file() else sys.executable
    raise SystemExit(subprocess.call([python, "-X", "utf8", str(builder), "prepare", *sys.argv[1:]]))
