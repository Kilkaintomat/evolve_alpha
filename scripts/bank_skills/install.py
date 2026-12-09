"""Offline installer packaged as a Python zipapp. All paths are under the chosen checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def activate(project, check):
    src = project / ".agents/skills"
    dst = project / ".gigacode/skills"
    copies, kept = [], []
    for skill in sorted(src.iterdir()):
        if not (skill / "SKILL.md").is_file():
            continue
        target = dst / skill.name
        if not target.resolve().is_relative_to(project):
            raise ValueError(f"Skill path outside the project: {target}")
        if (target / "SKILL.md").is_file():
            kept.append(skill.name)
        elif target.exists():
            raise ValueError(f"Incomplete local skill: {target}. Move it aside and retry.")
        else:
            copies.append((skill, target))
    if not check and copies:
        dst.mkdir(parents=True, exist_ok=True)
        for skill, target in copies:
            with tempfile.TemporaryDirectory(dir=dst) as tmp:
                ready = Path(tmp) / skill.name
                shutil.copytree(skill, ready, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                ready.rename(target)
    return len(copies), kept


def install(root, check):
    if not (root / "scripts/run_alpha.sh").is_file() or not (root / "nabla/scripts/af.py").is_file():
        raise ValueError("Set --root to the directory containing both scripts/run_alpha.sh and nabla/")
    with zipfile.ZipFile(sys.argv[0]) as z:
        manifest = json.loads(z.read("manifest.json"))
        patches = []
        for name, spec in manifest["files"].items():
            target = root / name
            if target.is_symlink() or not target.resolve().is_relative_to(root):
                raise ValueError(f"Unexpected symlink: {target}")
            before = digest(target.read_bytes()) if target.exists() else "absent"
            if before == spec["sha256"]:
                continue
            if before not in spec["from"]:
                raise ValueError(f"Different local version: {name}. Compare it before applying this update.")
            patches.append(z.read(spec["from"][before]))
        patch = b"".join(patches)
        # Git also supports an extracted workstation archive without .git.
        args = ["git", "-C", str(root), "apply", "--whitespace=nowarn"]
        if patch:
            subprocess.run([*args, "--check", "-"], input=patch, check=True)
        # Check registrations against the final canonical sources before changing the checkout.
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp)
            for sub in (".agents/skills", ".gigacode/skills"):
                old = root / "nabla" / sub
                if old.is_dir():
                    dest = sample / "nabla" / sub
                    shutil.copytree(old, dest, symlinks=True)
            if patch:
                subprocess.run(["git", "-C", str(sample), "apply", "--whitespace=nowarn",
                                "--include=nabla/.agents/skills/**", "-"], input=patch, check=True)
            count, kept = activate(sample / "nabla", True)
        if not check:
            if patch:
                subprocess.run([*args, "-"], input=patch, check=True)
            for name, spec in manifest["files"].items():
                if digest((root / name).read_bytes()) != spec["sha256"]:
                    raise ValueError(f"Installed file differs from the release: {name}")
            activate(root / "nabla", False)
        print(f"{'Check passed' if check else 'Installed'}: {len(patches)} source changes, "
              f"{count} new GigaCode skills. Project: {root / 'nabla'}")
        if kept:
            print("Kept existing GigaCode registrations:", ", ".join(kept))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--check", action="store_true", help="Validate the update without writing to the project")
    args = parser.parse_args()
    try:
        install(args.root.resolve(), args.check)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
