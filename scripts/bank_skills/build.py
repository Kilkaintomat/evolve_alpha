"""Build the small bank update on a connected workstation from pinned Git objects."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
BANK = "a3c48f6361aea2bc668d80e53c24672bd8c55105"
PRESTART = "9fdbb1e53a645420df3df90658bbefe34147c303"
NABLA_MAIN = "df86014070b15294de625e33362d803e545d4a24"
NABLA_FEATURE = "f4fcc07a27e52c2cb0403afbab66e1ff6af1cc46"
LOADERS = {
    "cbr-ruonia": "load_ruonia.py",
    "moex-candles-1d": "load_candles_1d.py",
    "moex-eod": "load_eod.py",
    "moex-index-candles": "load_index_candles.py",
    "finam-feather-cache": "build_cache.py",
    "finam-candles-30m": None,  # The maintained entry point is scripts/finam_bars.py.
}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def content(repo, rev, path):
    return git(repo, "show", f"{rev}:{path}")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def extras(main, feature):
    paths = ["scripts/finam_bars.py", "src/alpha_factory/data/public_raw.py",
             "docs/data-catalog/sources/public-market-loaders.md",
             "experiments/reference/solo/h5_anomalies/features.md", ".agents/skills/feature-spec/SKILL.md"]
    for name, script in LOADERS.items():
        folder = ".agents/skills/" + name
        paths.extend([folder + "/SKILL.md", folder + "/source-notes.md"])
        if script:
            paths.append(folder + "/scripts/" + script)
    result = {f"nabla/{p}": content(main, NABLA_MAIN, p) for p in paths}
    # The bundled workstation has the research-bootstrap workflow under this path.
    key = "nabla/.agents/skills/feature-spec/SKILL.md"
    result[key] = result[key].replace(b"../../../docs/guided-research.md", b"../research-bootstrap/SKILL.md")
    for p in (".agents/skills/final-select/scripts/select_portfolio.py",
              "src/alpha_factory/evo/formulas.py", "src/alpha_factory/evo/requested.py"):
        result["nabla/" + p] = content(feature, NABLA_FEATURE, p)
    return result


def build(main, feature, output, release):
    release = git(ROOT, "rev-parse", "--verify", release + "^{commit}").decode().strip()
    # Diff only the source and operator docs. The build tool itself is producer-side.
    paths = ["nabla/.agents/skills", "nabla/src", "nabla/AGENTS.md", "nabla/README.md",
             "nabla/docs/bank-skills.md", "scripts/run_alpha.sh", "scripts/build_run_contract.py",
             "scripts/evolution_prompt_builder.py", "src/alpha_factors", "src/alpha_runtime",
             "src/gigaevo_core/gigaevo"]
    payload = extras(main, feature)
    manifest, patches = {}, {}
    for base in (BANK, PRESTART):
        subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", base, release], check=True)
        changed = git(ROOT, "diff", "--name-only", "--no-renames", base, release, "--", *paths)
        for p in changed.decode().splitlines():
            target = content(ROOT, release, p)
            if p in payload:
                raise ValueError(f"Overlapping sources for {p}")
            entry = manifest.setdefault(p, {"sha256": sha(target), "from": {}})
            existed = bool(git(ROOT, "ls-tree", base, "--", p))
            old = sha(content(ROOT, base, p)) if existed else "absent"
            patch = git(ROOT, "diff", "--binary", "--no-ext-diff", "--no-renames", base, release, "--", p)
            key = "patch/" + sha(patch)
            patches[key] = patch
            entry["from"][old] = key
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for p, data in payload.items():
            dest = stage / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            diff = subprocess.run(["git", "diff", "--no-index", "--binary", "--", "/dev/null", p],
                                  cwd=stage, stdout=subprocess.PIPE)
            if diff.returncode != 1:
                raise ValueError(f"Cannot build patch for {p}")
            key = "patch/" + sha(diff.stdout)
            patches[key] = diff.stdout
            manifest[p] = {"sha256": sha(data), "from": {"absent": key}}
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        files = {"__main__.py": Path(__file__).with_name("install.py").read_bytes(),
                 "manifest.json": json.dumps({"release": release, "files": manifest}, sort_keys=True).encode(),
                 **patches}
        for name, data in sorted(files.items()):
            # A build from the same revisions has the same checksum regardless of the build date.
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    print(f"{output}: {output.stat().st_size} bytes, {len(manifest)} source files, {sha(output.read_bytes())}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nabla-main", required=True, type=Path)
    parser.add_argument("--nabla-feature", required=True, type=Path)
    parser.add_argument("--release", default="HEAD")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    build(args.nabla_main, args.nabla_feature, args.out, args.release)
