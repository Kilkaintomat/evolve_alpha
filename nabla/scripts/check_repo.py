#!/usr/bin/env python3
"""Local structural checks for this skeleton; no network or research execution."""

import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "README.md", "AGENTS.md", "ARCHITECTURE.md", "docs/index.md",
    "docs/design-docs/repository-layout.md", "templates/research-project/README.md",
    ".agents/skills/README.md",
)


def check() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT, capture_output=True, check=True,
    )
    names = sorted(set(result.stdout.decode().strip("\0").split("\0")) - {""})
    errors = []
    for name in REQUIRED:
        if name not in names or not (ROOT / name).is_file():
            errors.append(f"Missing repository entry point: {name}")
    if (ROOT / "AGENTS.md").exists() and len((ROOT / "AGENTS.md").read_text().splitlines()) > 100:
        errors.append("AGENTS.md exceeds 100 lines: move details into linked docs")

    for name in names:
        path = ROOT / name
        if not path.is_file():
            errors.append(f"Tracked file missing: {name}")
            continue
        if name.startswith(".github/workflows/") or path.name == ".pre-commit-config.yaml":
            errors.append(f"CI/hooks outside current scope: {name}")
        if path.suffix not in {".md", ".json", ".py"}:
            continue
        try:
            content = path.read_text(encoding="utf-8")
            if path.suffix == ".json":
                json.loads(content)
            elif path.suffix == ".py":
                ast.parse(content, filename=name)
            else:
                # This repository uses inline Markdown links, not reference-style links.
                for target in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", content):
                    target = target.strip("<>")
                    url = urlsplit(target)
                    if url.scheme or url.netloc or not url.path:
                        continue
                    linked = (path.parent / unquote(url.path)).resolve()
                    if not linked.is_relative_to(ROOT) or not linked.exists():
                        errors.append(f"{name}: broken/nonportable local link: {target}")
                if path.name == "SKILL.md":
                    match = re.match(r"^---\n(.*?)\n---\n", content, re.S)
                    if not match:
                        errors.append(f"{name}: missing frontmatter")
                    else:
                        fields = dict(re.findall(r"^(name|description): (.+)$", match[1], re.M))
                        if fields.get("name") != path.parent.name or not fields.get("description"):
                            errors.append(f"{name}: invalid skill name/description")
        except (ValueError, SyntaxError, UnicodeError) as exc:
            errors.append(f"{name}: {exc}")
    print(f"Inspected {len(names)} repository files (ignored local work excluded)")
    return errors


if __name__ == "__main__":
    try:
        problems = check()
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Cannot list repository files: {exc.stderr.decode().strip()}")
    for problem in problems:
        print(f"ERROR: {problem}", file=sys.stderr)
    if problems:
        sys.exit(1)
    print("PASS: structure, file links, JSON, Python syntax and skill headers")
