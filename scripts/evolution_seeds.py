"""Read explicit seed sources without importing candidate code. Publish immutable engine pools."""
import ast
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path, PureWindowsPath
import shutil
import tempfile
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_file(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def member(root, name):
    if not isinstance(name, str) or not name or PureWindowsPath(name).anchor or ".." in PureWindowsPath(name).parts:
        raise ValueError(f"Invalid relative seed reference in {root}: {name!r}")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or path.suffix.lower() != ".py" or not path.is_file():
        raise ValueError(f"Missing or invalid seed in {root}: {name!r}")
    return path


def source_files(path):
    if path.is_dir():
        # A manifest defines the selected set even if other Python files are nearby.
        choices = [path / n for n in ("pool.json", "index.json", "summary.json") if (path / n).is_file()]
        if len(choices) > 1:
            raise ValueError(f"Choose a seed manifest explicitly: {choices}")
        if choices:
            yield from source_files(choices[0])
            return
        sets = [p for p in (path / "initial_seeds", path / "all_elites") if p.is_dir()]
        if len(sets) > 1:
            raise ValueError(f"Choose initial_seeds or all_elites in {path}")
        if sets:
            yield from source_files(sets[0])
            return
        pattern = "*/strategy.py" if path.name == "all_elites" else "**/*.py"
        paths = sorted(p for p in path.glob(pattern) if not p.name.startswith("_")
                       and not any(part.startswith(".") for part in p.relative_to(path).parts))
        if not paths:
            raise ValueError(f"No Python seeds in {path}")
        for p in paths:
            yield p, None
    elif path.suffix.lower() == ".py":
        yield path, None
    elif path.suffix.lower() == ".json":
        doc = json_file(path)
        if not isinstance(doc, dict):
            raise ValueError(f"Invalid seed manifest: {path}")
        if str(doc.get("format_version", "")).startswith("nabla-evolution-pool/"):
            for parent in doc["parents"]:
                yield member(path.parent, parent["program_file"]), parent.get("program_sha256")
        elif isinstance(doc.get("files"), list):
            if doc.get("count", len(doc["files"])) != len(doc["files"]):
                raise ValueError(f"Seed count differs in {path}")
            for name in doc["files"]:
                yield member(path.parent, name), None
        elif isinstance(doc.get("elites"), list):
            for ident in doc["elites"]:
                yield member(path.parent / "candidates", f"{ident}.py"), None
        elif isinstance(doc.get("admitted"), list):
            for ident in doc["admitted"]:
                yield member(path.parent / "all_elites", f"{ident}/strategy.py"), None
        else:
            raise ValueError(f"Unknown seed manifest: {path}")
    else:
        raise ValueError(f"Expected a seed file, folder or manifest: {path}")


@contextmanager
def open_source(path):
    """Unpack only programs and known manifests; keep archive member names in provenance."""
    if path.suffix.lower() != ".zip" or path.is_dir():
        yield path, str
        return
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as archive:
        root = Path(tmp).resolve()
        for item in archive.infolist():
            parts = PureWindowsPath(item.filename)
            if parts.anchor or ".." in parts.parts:
                raise ValueError(f"Invalid member of {path}: {item.filename!r}")
            if item.is_dir() or any(p.startswith(".") or p == "__MACOSX" for p in parts.parts):
                continue
            if parts.suffix.lower() != ".py" and parts.name not in {"index.json", "pool.json", "summary.json"}:
                continue
            target = root.joinpath(*parts.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(item) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
        folder = root
        children = list(folder.iterdir())
        while len(children) == 1 and children[0].is_dir() and folder.name != "all_elites":
            folder = children[0]
            children = list(folder.iterdir())
        yield folder, lambda p: f"{path}!/{p.relative_to(root).as_posix()}"


def collect(sources, stock):
    programs, origins = {}, {}
    for source in sources:
        count = 0
        with open_source(source) as (location, describe):
            for path, expected in source_files(location):
                data = path.read_bytes()
                digest = sha(data)
                if expected is not None and expected != digest:
                    raise ValueError(f"Seed SHA-256 differs from manifest: {path}")
                data = data.removeprefix(b"\xef\xbb\xbf")
                digest = sha(data)
                if digest not in programs:
                    try:
                        nodes = ast.parse(data.decode("utf-8-sig"), filename=str(path)).body
                    except (SyntaxError, UnicodeError) as exc:
                        raise ValueError(f"Invalid Python seed {path}: {exc}") from exc
                    if stock:
                        entries = [n.args for n in nodes if isinstance(n, ast.FunctionDef) and n.name == "entrypoint"]
                        if (len(entries) != 1 or len(entries[0].posonlyargs + entries[0].args) != 1
                                or entries[0].vararg or entries[0].kwarg or entries[0].kwonlyargs):
                            raise ValueError(f"{path}: stock seed must define entrypoint(panel); for a different strategy use --runner handoff")
                    programs[digest] = data
                    origins[digest] = []
                origins[digest].append(describe(path))
                count += 1
        if not count:
            raise ValueError(f"Empty seed source: {source}")
    return programs, origins


def seed_index(programs):
    return {f"seed_{i:06d}.py": digest for i, digest in enumerate(programs, 1)}


def verify_pool(folder, index):
    manifest = json_file(folder / "index.json")
    actual = {p.name: sha(p.read_bytes()) for p in folder.glob("*.py")}
    if actual != index or manifest != {"count": len(index), "files": list(index)}:
        raise ValueError(f"Staged seed pool has changed: {folder}")


def install_pool(base, programs, index):
    identity = sha("\n".join(index.values()).encode("ascii"))
    target = base / ("imported_" + identity)
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            folder = Path(tmp) / "pool"
            folder.mkdir()
            for name, checksum in index.items():
                (folder / name).write_bytes(programs[checksum])
            save_json(folder / "index.json", {"count": len(index), "files": list(index)})
            try:
                folder.rename(target)
            except OSError:
                if not target.is_dir():
                    raise
    verify_pool(target, index)
    return target
