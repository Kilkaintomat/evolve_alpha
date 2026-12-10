"""Score each published stock seed on TRAIN with the real local evolution runner."""
import argparse
import json
from pathlib import Path
import sys

NABLA = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(NABLA / "scripts"))
from evolution_engine import invoke


def check(pool, out, panel=None, config=None):
    pool = pool.expanduser().resolve()
    if pool.is_dir():
        pool = pool / "pool.json"
    manifest = json.loads(pool.read_bytes())
    if (not str(manifest.get("format_version", "")).startswith("nabla-evolution-pool/")
            or manifest.get("family", "stock") != "stock"):
        raise ValueError("Для проверки на панели альф передайте stock pool.json")
    parents = manifest.get("parents")
    if not isinstance(parents, list) or not parents:
        raise ValueError("В пуле нет программ")
    if any(not isinstance(p, dict) or not all(isinstance(p.get(k), str) and p[k] for k in
               ("id", "program_file", "program_sha256")) for p in parents):
        raise ValueError("Для каждой программы в pool.json укажите id, program_file и program_sha256")
    ids = {p["id"] for p in parents}
    paths = {(pool.parent / p["program_file"]).resolve(): p["id"] for p in parents}
    if len(ids) != len(parents) or len(paths) != len(parents):
        raise ValueError("Пул содержит повторяющиеся ID или пути программ")
    out = out.expanduser().resolve()
    args = ["prepare", "--runner", "local", "--seeds", str(pool), "--mutations", "0", "--out", str(out)]
    for flag, path in (("--panel", panel), ("--config", config)):
        if path:
            args.extend([flag, str(path.expanduser().resolve())])
    status = invoke(NABLA, "evolution_prompt_builder.py", *args)
    if status:
        return status
    prepared = json.loads((out / "prepared.json").read_bytes())
    if len(prepared["seeds"]) != len(parents):
        raise ValueError("Число уникальных программ в стартовом пуле отличается от числа идей")
    status = invoke(NABLA, "evolution_prompt_builder.py", "launch", "--prepared", str(out))
    state = out / "run/state.json"
    if not state.exists():
        return status or 1
    accepted = set()
    for row in json.loads(state.read_bytes())["records"]:
        source, = prepared["sources"][row["origin"]]
        ident = paths[Path(source).resolve()]
        if row["status"] == "scored":
            accepted.add(ident)
            print(f"{ident}: TRAIN fitness={row['fitness']:.6g}")
        else:
            print(f"{ident}: {row['status']} — {row.get('error', '')}")
    print(f"TRAIN: {len(accepted)}/{len(parents)}. {state}")
    return status or int(accepted != ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--panel", type=Path)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    try:
        sys.exit(check(args.pool, args.out, args.panel, args.config))
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(str(exc))
