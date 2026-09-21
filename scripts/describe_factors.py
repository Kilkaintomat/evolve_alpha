#!/usr/bin/env python
"""Паспорт каждого фактора, попавшего хотя бы в один набор: что читает, чем считает.

Разбор детерминированный, по AST исходника. Ни один вызов LLM здесь не делается:
поле `summary` остаётся пустым и заполняется отдельным проходом, когда понадобится
гладкая фраза. Всё остальное — факты из кода.

Откуда берётся исходник:
  пул 448          experiments/pool_448/factors/<fid>/factor.py
  библиотеки       experiments/exp_<N>/all_elites/<fid>/strategy.py
                   experiments/exp_<N>/selected_<вариант>/<fid>/factor.py

    PYTHONPATH=src .venv/bin/python scripts/describe_factors.py

Пишет `site/factor_cards.json`: {fid: {fields, windows, ops, origin, steps, summary}}.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEMBERS = [ROOT / "experiments" / d / "set_members.json"
           for d in ("fullfit_compare", "contourB_exp_909", "contourB_exp_910")]

# Операторы DSL и их человеческое чтение. Ключи сверены с helper.py __all__ и
# seed_pools/ops.py; то, чего здесь нет, попадает в карточку своим именем.
OPS = {
    "RANK": "ранг по срезу", "ZSCORE": "z-счёт по срезу", "SCALE": "нормировка по срезу",
    "TS_MEAN": "среднее за окно", "TS_STD": "разброс за окно", "TS_SKEW": "асимметрия за окно",
    "TS_MAX": "максимум за окно", "TS_MIN": "минимум за окно", "TS_SUM": "сумма за окно",
    "TS_RANK": "ранг внутри окна", "TS_ARGMAX": "дни до максимума",
    "TS_ARGMIN": "дни до минимума", "EMA": "экспоненциальное сглаживание",
    "DELTA": "приращение за окно", "SHIFT": "сдвиг назад",
    "DECAYLINEAR": "линейно затухающее среднее", "REGBETA": "бета регрессии",
    "CORR": "корреляция по срезу", "TS_CORR": "корреляция за окно",
    "SIGN": "знак", "LOG": "логарифм", "COVARIANCE": "ковариация за окно",
    "SIGNEDPOWER": "степень с сохранением знака", "PRODUCT": "произведение за окно",
    "SLOPE_T": "наклон тренда", "RSQUARE_T": "качество тренда",
    "RESI_T": "остаток тренда", "QUANTILE": "квантиль за окно",
    "GREATER": "поэлементный максимум", "LESS": "поэлементный минимум",
    "IMAX": "индекс максимума", "IMIN": "индекс минимума",
    "SMA_CN": "сглаживание SMA_CN", "WMA_CN": "взвешенное среднее WMA_CN",
    "COUNT": "счёт выполнений условия", "SUMIF": "сумма по условию",
    "HIGHDAY": "дни с максимума", "LOWDAY": "дни с минимума",
    "REGRESI": "остаток регрессии",
}
FIELDS = {
    "close": "цена закрытия", "open": "цена открытия", "high": "максимум дня",
    "low": "минимум дня", "vwap": "средневзвешенная цена", "volume": "объём",
    "amount": "оборот", "ret": "доходность", "mkt_ret": "доходность рынка",
    "brent": "Brent", "usdrub": "курс доллара", "imoex": "IMOEX",
}
# Шаговые комментарии мутанта: "# 1. Liquidity filter: ..." или "# 2) ...".
STEP_RE = re.compile(r"^\s*#\s*(\d+)[.)]\s+(.{4,140})$")


def source_of(fid: str) -> Path | None:
    """Первый найденный исходник фактора; порядок отражает надёжность источника."""
    candidates = [ROOT / "experiments" / "pool_448" / "factors" / fid / "factor.py"]
    for exp in ("exp_22", "exp_909", "exp_910"):
        base = ROOT / "experiments" / exp
        candidates.append(base / "all_elites" / fid / "strategy.py")
        for variant in ("strong", "ensemble", "ensemble_nobh"):
            candidates.append(base / f"selected_{variant}" / fid / "factor.py")
    return next((p for p in candidates if p.is_file()), None)


def parse_card(text: str) -> dict:
    """Факты из исходника: поля панели, окна, операторы, происхождение, шаги."""
    card: dict = {"fields": [], "windows": [], "ops": [], "origin": None, "steps": []}
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        card["error"] = f"не разобрался: {exc}"
        return card

    fields: set[str] = set()
    windows: set[int] = set()
    ops: list[str] = []
    for node in ast.walk(tree):
        # panel['close'] и panel["close"]
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            key = node.slice
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                if node.value.id in ("panel", "p"):
                    fields.add(key.value)
        if not isinstance(node, ast.Call):
            continue
        name = None
        if isinstance(node.func, ast.Name):
            name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            name = node.func.attr
        if name in OPS and name not in ops:
            ops.append(name)
        # Окно — целочисленный аргумент оператора DSL, rolling/ewm/shift.
        if name in OPS or name in ("rolling", "ewm", "shift"):
            for arg in list(node.args) + [kw.value for kw in node.keywords]:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, int):
                    if 2 <= arg.value <= 500:
                        windows.add(int(arg.value))

    doc = ast.get_docstring(tree)
    if doc:
        # Сид несёт формулу статьи первой строкой: она информативнее любого пересказа.
        card["origin"] = " ".join(doc.strip().splitlines()[0].split())[:400]

    steps = []
    for line in text.splitlines():
        m = STEP_RE.match(line)
        if m:
            steps.append(" ".join(m.group(2).split()))
    card["steps"] = steps[:8]

    card["fields"] = sorted(fields)
    card["windows"] = sorted(windows)
    card["ops"] = ops
    return card


def autotext(card: dict) -> str:
    """Одна фраза из фактов карточки: читаемая и заведомо верная."""
    parts = []
    if card["fields"]:
        names = [FIELDS.get(f, f) for f in card["fields"]]
        parts.append("Читает " + ", ".join(names) + ".")
    if card["windows"]:
        w = card["windows"]
        shown = ", ".join(str(x) for x in w[:6]) + (" и другие" if len(w) > 6 else "")
        parts.append(f"Окна: {shown}.")
    if card["ops"]:
        names = [OPS.get(o, o) for o in card["ops"][:6]]
        parts.append("Операции: " + ", ".join(names) + ".")
    return " ".join(parts) or "Разбор не дал фактов, смотри исходник."


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="site/factor_cards.json")
    args = ap.parse_args()

    wanted: set[str] = set()
    for path in MEMBERS:
        if not path.is_file():
            raise SystemExit(f"нет {path.relative_to(ROOT)}: сначала export_set_members.py")
        data = json.loads(path.read_text())
        for entry in data["sets"].values():
            wanted.update(f["fid"] for f in entry.get("factors", []))
            for group in (entry.get("groups") or {}).values():
                wanted.update(g["fid"] if isinstance(g, dict) else g for g in group)

    print(f"уникальных факторов в наборах: {len(wanted)}")
    cards: dict[str, dict] = {}
    missing = []
    for fid in sorted(wanted):
        path = source_of(fid)
        if path is None:
            missing.append(fid)
            continue
        card = parse_card(path.read_text())
        card["source"] = str(path.relative_to(ROOT))
        card["auto"] = autotext(card)
        card["summary"] = None   # заполняется отдельным проходом, когда нужна гладкая фраза
        cards[fid] = card

    out = ROOT / args.out
    out.write_text(json.dumps({"ops": OPS, "fields": FIELDS, "cards": cards},
                              ensure_ascii=False, indent=1))
    with_origin = sum(1 for c in cards.values() if c.get("origin"))
    with_steps = sum(1 for c in cards.values() if c.get("steps"))
    print(f"карточек: {len(cards)}, с докстрингом источника: {with_origin}, "
          f"с шагами мутации: {with_steps}")
    if missing:
        print(f"НЕ НАЙДЕН исходник: {len(missing)}  {missing[:8]}")
    print(f"wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
