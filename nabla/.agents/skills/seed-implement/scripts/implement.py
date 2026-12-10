"""Build three separate Python parents from reviewed cards or the user's three specifications."""
import argparse
import json
from pathlib import Path
import sys

NABLA = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(NABLA / "scripts"), str(NABLA / ".agents/skills/evolution-prompt-builder/scripts")]
from evolution_engine import engine_root
from idea_seeds import reviewed_cards, reviewed_entries, write_seed_pool
import loop


def batch(args):
    if args.loop:
        result = args.loop.expanduser().resolve()
        if result.is_dir():
            result = result / "result.json"
        entries, origin = reviewed_entries(result)
        if args.idea_id and (len(args.idea_id) != 3 or len(set(args.idea_id)) != 3):
            raise ValueError("Укажите три разных --idea-id либо опустите этот параметр")
        cards = reviewed_cards(entries, args.idea_id)[:3]
        provenance = {"idea_loop": origin}
    else:
        if args.idea_id:
            raise ValueError("--idea-id применяется к результату --loop")
        path = args.ideas.expanduser().resolve()
        raw = path.read_bytes()
        rows = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=loop.unique_keys, parse_constant=loop.invalid_number)
        if not isinstance(rows, list):
            raise ValueError("--ideas ожидает JSON-массив из трёх заданных идей. Для idea-loop передайте --loop result.json")
        cards = []
        for ident, row in loop.records_by_id(rows, "ideas").items():
            if not (isinstance(row.get("signal"), (str, dict)) and loop.filled(row["signal"])):
                raise ValueError(f"Укажите описание или формулу signal для {ident}")
            cards.append({k: v for k, v in row.items() if k not in {"round", "program_file"}})
        provenance = {"user_ideas": {"path": str(path), "sha256": loop.sha(raw)}}
    if len(cards) != 3:
        raise ValueError(f"Для набора нужны три идеи, доступно {len(cards)}")
    folder = args.out.expanduser().resolve()
    if folder.exists() and not (folder / "seed-plan.json").is_file() and any(folder.iterdir()):
        raise ValueError(f"Выберите пустой каталог для нового набора: {folder}")
    engine = engine_root(NABLA)
    if not (engine / "scripts/evolution_seeds.py").is_file():
        raise ValueError("Укажите совместимую копию evolve_alpha через NABLA_EVOLVE_ROOT")
    sys.path.insert(0, str(engine / "scripts"))
    from evolution_seeds import collect

    def validate(paths):
        programs, _ = collect(paths, stock=args.family == "stock")
        if len(programs) != 3:
            raise ValueError("Две идеи дали идентичные Python-файлы. Проверьте реализации по ID")

    return write_seed_pool(cards, folder, dict(provenance, family=args.family), {},
                           engine if args.family == "stock" else None, validate_files=validate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--loop", type=Path, help="Completed idea-loop directory or result.json")
    src.add_argument("--ideas", type=Path, help="UTF-8 JSON array with three user-supplied id/signal cards")
    parser.add_argument("--idea-id", action="append")
    parser.add_argument("--family", choices=("stock", "strategy"), default="stock")
    parser.add_argument("--out", type=Path, required=True, help="Workspace for editable drafts and published pools")
    try:
        print(batch(parser.parse_args()))
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(str(exc))
