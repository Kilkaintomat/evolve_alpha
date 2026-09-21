#!/usr/bin/env python3
"""Справка по одному слову. Ничего не надо помнить — спроси.

    python3 scripts/whatis.py f2_ic
    python3 scripts/whatis.py exp_905
    python3 scripts/whatis.py эмбарго
    python3 scripts/whatis.py            # весь список слов

Источники:
  site/glossary.json        — термины проекта с указанием, откуда взято
  .planning/inventory.json  — прогоны эволюции (собирается inventory_experiments.py)
"""

from __future__ import annotations

import difflib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GLOSSARY = REPO / "site" / "glossary.json"
INVENTORY = REPO / ".planning" / "inventory.json"

WIDTH = 78


def wrap(text: str, indent: str = "  ") -> str:
    words, line, out = text.split(), "", []
    for word in words:
        if len(line) + len(word) + 1 > WIDTH - len(indent):
            out.append(indent + line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        out.append(indent + line)
    return "\n".join(out)


def load_glossary() -> dict[str, dict]:
    if not GLOSSARY.is_file():
        return {}
    data = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if isinstance(v, dict)}


def load_runs() -> dict[str, dict]:
    if not INVENTORY.is_file():
        return {}
    data = json.loads(INVENTORY.read_text(encoding="utf-8"))
    return {r["name"]: r for r in data.get("runs", [])}


def show_run(rec: dict) -> None:
    print()
    print(rec["story"])
    if rec.get("notes"):
        print()
        print("  что с ним не так:")
        for note in rec["notes"]:
            print(wrap("- " + note, indent="  "))
    if rec.get("stage2"):
        print()
        print("  отборы в каталоге:")
        for s in rec["stage2"]:
            porog = f"{s['sign_s']} из {s['sign_k']}" if s.get("sign_s") else "порог не записан"
            print(f"    {s['file']:32} допущено {s['admitted']}, {porog}")
    print()
    print(f"  где лежит: {rec['path']}")
    print()


def show_term(key: str, rec: dict) -> None:
    print()
    print(f"{rec.get('t', key)}")
    print()
    print(wrap(rec.get("d", "")))
    if rec.get("src"):
        print()
        print(f"  откуда: {rec['src']}")
    print()


def main() -> None:
    glossary = load_glossary()
    runs = load_runs()

    if len(sys.argv) < 2:
        print("\nслова, про которые можно спросить:\n")
        print(wrap(", ".join(sorted(glossary))))
        if runs:
            print()
            print(wrap(", ".join(sorted(runs))))
        print()
        return

    query = " ".join(sys.argv[1:]).strip()
    low = query.lower()

    # точное совпадение
    for name, rec in runs.items():
        if low in (name.lower(), name.lower().replace("exp_", "exp")):
            show_run(rec)
            return
    for key, rec in glossary.items():
        if key.lower() == low:
            show_term(key, rec)
            return

    # по вхождению в название или в текст
    hits = [
        (key, rec)
        for key, rec in glossary.items()
        if low in key.lower() or low in (rec.get("t", "") + rec.get("d", "")).lower()
    ]
    if len(hits) == 1:
        show_term(*hits[0])
        return
    if hits:
        print("\nнашлось несколько:\n")
        for key, rec in hits[:12]:
            print(f"  {key:24} {rec.get('t', '')}")
        print()
        return

    close = difflib.get_close_matches(low, list(glossary) + list(runs), n=5, cutoff=0.5)
    print(f"\nпро «{query}» ничего нет.")
    if close:
        print("возможно: " + ", ".join(close))
    print("без аргументов — весь список слов.\n")


if __name__ == "__main__":
    main()
