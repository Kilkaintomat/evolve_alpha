"""Adapt a completed idea-review loop to the paired engine's seed manifest."""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "idea-review/scripts"))


def result_path(source):
    if source.is_dir():
        if source.name in {"round-1", "round-2"} and any((source / name).is_file() for name in ("ideas.json", "request.json")):
            raise ValueError("Передайте корень завершённого idea-loop или итоговый result.json")
        result = source / "result.json"
        if ((source / "round-1/ideas.json").is_file() or (source / "round-1/handoff.json").is_file()
                or (result.is_file() and looks_like_result(result.read_bytes()))):
            return result
    elif source.suffix.lower() == ".json" and source.is_file() and looks_like_result(source.read_bytes()):
        return source
    elif source.name in {"ideas.json", "review.json", "verified.json", "handoff.json", "request.json"} and source.parent.name in {"round-1", "round-2"}:
        raise ValueError("Передайте итоговый result.json из корня завершённого idea-loop")
    elif source.suffix.lower() == ".zip" and source.is_file():
        with zipfile.ZipFile(source) as archive:
            for name in archive.namelist():
                if name.endswith("round-1/ideas.json") or (Path(name).name == "result.json" and
                        looks_like_result(archive.read(name))):
                    raise ValueError(f"Распакуйте {source} и передайте папку idea-loop или её result.json")
    return None


def looks_like_result(raw):
    try:
        doc = json.loads(raw)
    except (ValueError, UnicodeError):
        return False
    return isinstance(doc, dict) and "entries" in doc and ("rounds" in doc or "question" in doc)


def reviewed_entries(path):
    import loop

    raw = path.read_bytes()
    result = loop.read_object(raw, str(path))
    rounds = result.get("rounds")
    if not isinstance(rounds, list) or len(rounds) not in (1, 2) or not isinstance(result.get("entries"), dict):
        raise ValueError(f"Нужен результат завершённого idea-loop: {path}")
    for record in rounds:
        if not isinstance(record, dict) or not all(re.fullmatch(r"[0-9a-f]{64}", str(record.get(key, "")))
                                                  for key in ("ideas_sha256", "review_sha256", "source_sha256")):
            raise ValueError(f"Некорректная запись раунда в {path}")
    archived = any((path.parent / f"round-{i}").exists() for i in (1, 2))
    if archived and loop.replay_result(path.parent) != result:
        raise ValueError(f"{path} расходится с зафиксированными решениями раундов")
    entries = result["entries"]
    for ident, row in entries.items():
        if (not isinstance(row, dict) or type(row.get("round")) is not int or not 1 <= row["round"] <= len(rounds)
                or any(not isinstance(row.get(k), dict) or row[k].get("id") != ident for k in ("idea", "review"))):
            raise ValueError(f"Некорректная карточка idea-loop: {ident}")
    ideas = loop.validate_pool(dict(question=result.get("question"), source_gaps=result.get("source_gaps"),
                                    ideas=[row["idea"] for row in entries.values()]))
    loop.validate_decisions([row["review"] for row in entries.values()], ideas)
    return entries, {"path": str(path), "sha256": loop.sha(raw), "round_files_verified": archived}


def stock_expression(signal, engine):
    # Only the explicitly typed, complete formula may be compiled without interpretation.
    if engine is None or not isinstance(signal, dict) or set(signal) != {"expression"}:
        return None
    if not (engine / "scripts/local_mutation.py").is_file():
        raise ValueError("Укажите совместимый движок через NABLA_EVOLVE_ROOT")
    sys.path.insert(0, str(engine / "scripts"))
    from local_mutation import candidate_source, expression
    try:
        formula, _, fields = expression(signal["expression"])
    except (ValueError, SyntaxError):
        return None
    if "parent" in fields:
        return None
    return candidate_source("", formula, 0).encode("utf-8")


def seed_manifest(result, folder, selected, supplied, engine):
    entries, origin = reviewed_entries(result)
    cards = reviewed_cards(entries, selected)
    if supplied.keys() - {card["id"] for card in cards}:
        raise ValueError("Реализация указана для ID вне выбранного набора test")
    return write_seed_pool(cards, folder, {"idea_loop": origin}, supplied, engine)


def reviewed_cards(entries, selected):
    eligible = {key: row for key, row in entries.items() if row["review"]["decision"] == "test"}
    if selected:
        unavailable = set(selected) - eligible.keys()
        if unavailable:
            raise ValueError("Нет итогового решения test для ID: " + ", ".join(sorted(unavailable)))
        eligible = {key: eligible[key] for key in dict.fromkeys(selected)}
    if not eligible:
        raise ValueError("В result.json нет карточек с итоговым решением test")
    return [{"id": ident, "round": row["round"],
             **{key: row["idea"][key] for key in ("title", "mechanism", "signal", "target", "baseline", "execution_costs")}}
            for ident, row in eligible.items()]


def write_seed_pool(cards, folder, provenance, supplied, engine, *, validate_files=None):
    import loop

    planned = []
    for i, card in enumerate(cards, 1):
        header = {"id": card["id"]}
        if "round" in card:
            header["round"] = card["round"]
        header["program_file"] = f"seed_{i:04}.py"
        planned.append({**header, **card})
    cards = planned
    loop.save_once(folder / "seed-plan.json", {**provenance, "cards": cards})
    parents = []
    missing = []
    programs = {}
    for card in cards:
        ident, filename = card["id"], card["program_file"]
        path = supplied.get(ident, folder / filename)
        if path.is_file():
            raw = path.read_bytes()
            source = str(path)
        elif ident not in supplied:
            raw = stock_expression(card["signal"], engine)
            source = "idea.signal.expression"
        else:
            raise ValueError(f"Файл реализации для {ident} отсутствует: {path}")
        if raw is None:
            missing.append(f"{ident} → {path}")
            continue
        if not raw.strip():
            raise ValueError(f"Пустой код сида {ident}: {path}")
        programs[filename] = raw
        parent = {"id": ident}
        if "round" in card:
            parent["round"] = card["round"]
        parent.update(program_file=filename, source_ref=source, program_sha256=loop.sha(raw))
        parents.append(parent)
    if missing:
        raise ValueError(f"Нужны реализации по {folder / 'seed-plan.json'}: {', '.join(missing)}. "
                         "Сохраните файлы и повторите подготовку.")
    # Keep the reviewed idea -> exact program binding even if a draft is corrected later.
    revision = loop.sha(json.dumps(parents, sort_keys=True).encode())[:16]
    snapshot = folder / revision
    for name, raw in programs.items():
        loop.save_bytes_once(snapshot / name, raw)
    if validate_files is not None:
        validate_files([snapshot / name for name in programs])
    pool = snapshot / "pool.json"
    loop.save_once(pool, {"format_version": "nabla-evolution-pool/0.2-draft", **provenance, "parents": parents})
    return pool


def prepare_args(args, nabla):
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--seeds", type=Path, action="append", default=[])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--runner", choices=("local", "native", "handoff"))
    parser.add_argument("--idea-id", action="append", default=[])
    parser.add_argument("--idea-program", nargs=2, action="append", default=[], metavar=("ID", "PATH"))
    opts, rest = parser.parse_known_args(args)
    sources = [p.expanduser().resolve() for p in opts.seeds]
    results = [result_path(p) for p in sources]
    if not any(results):
        if opts.idea_id or opts.idea_program:
            raise ValueError("Для --idea-id и --idea-program передайте --seeds с результатом idea-loop")
        return args
    if not opts.out:
        raise ValueError("Для подготовки эволюции из idea-loop требуется --out")
    if sum(bool(path) for path in results) > 1 and (opts.idea_id or opts.idea_program):
        raise ValueError("Для выбора по ID передавайте один результат idea-loop за раз")
    supplied = {k: Path(v).expanduser().resolve() for k, v in opts.idea_program}
    if len(supplied) != len(opts.idea_program):
        raise ValueError("Каждому ID соответствует одна реализация")
    out = opts.out.expanduser().resolve()
    if out.exists():
        raise ValueError(f"Выберите новый каталог --out: {out}")
    rest.extend(["--out", str(out)])
    if opts.runner:
        rest.extend(["--runner", opts.runner])
    from evolution_engine import engine_root
    engine = None if opts.runner == "handoff" else engine_root(nabla)
    for i, (path, result) in enumerate(zip(sources, results), 1):
        if result:
            folder = out.with_name(out.name + ".idea-seeds") / str(i)
            path = seed_manifest(result, folder, opts.idea_id, supplied, engine)
            print(f"Пул idea-loop: {path}", flush=True)
        rest.extend(["--seeds", str(path)])
    return rest
