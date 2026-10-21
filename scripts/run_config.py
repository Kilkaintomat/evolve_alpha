#!/usr/bin/env python
"""Читает configs/run.yaml и печатает строки ИМЯ=значение для scripts/run_alpha.sh.

Лончер подставляет каждое значение только туда, где его не задал ключ командной строки
(приоритет: ключ > конфиг > DEF_*). Печатаются только непустые значения: пустая строка или
null в yaml значит «не задавать». Неизвестная секция или ключ это ошибка, а не молчаливый
пропуск: опечатка в конфиге не должна тихо вернуть умолчание.

Запуск: .venv/bin/python scripts/run_config.py configs/run.yaml
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

# (секция, ключ) -> имя переменной лончера или переменной окружения ALPHA_*.
MAPPING: dict[str, dict[str, str]] = {
    "evolution": {
        "model": "MODEL", "epochs": "EPOCHS", "candidates": "CANDIDATES",
        "parallel": "PARALLEL", "dags": "DAGS", "fitness": "FIT",
        "fitness_book": "FITBOOK", "seeds": "SEEDS", "turnover_penalty": "TURNOVER_PENALTY",
        "init_from": "INIT_FROM", "init_top": "INIT_TOP", "init_by": "INIT_BY",
    },
    "data": {
        "panel_dir": "PANEL_DIR", "fit_exclude": "FIT_EXCLUDE",
        "fit_exclude_embargo": "FIT_EXCLUDE_EMBARGO", "fitness_end": "FITNESS_END",
    },
    "book_fitness": {
        "tk_topk": "ALPHA_TK_TOPK", "tk_ndrop": "ALPHA_TK_NDROP", "fee_bps": "ALPHA_TK_FEE_BPS",
    },
    "universe": {
        "min_adv_rub": "ALPHA_UNIVERSE_MIN_ADV", "adv_window": "ALPHA_UNIVERSE_ADV_WINDOW",
        "min_history_bars": "ALPHA_UNIVERSE_MIN_HISTORY", "min_traded_frac": "ALPHA_UNIVERSE_MIN_TRADED",
        "max_names": "ALPHA_UNIVERSE_MAX_NAMES", "participation": "ALPHA_ADV_PARTICIPATION",
        "max_weight": "ALPHA_MAX_WEIGHT", "book_capital_rub": "ALPHA_BOOK_CAPITAL",
    },
    "postrun": {"gates": "GATES", "no_postrun": "NO_POSTRUN"},
    "redis": {"keep_after_run": "KEEP_REDIS"},
}


def _fmt(value) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float) and value.is_integer() and abs(value) >= 1e6:
        return f"{value:.0f}"          # 1.0e6 -> 1000000, как читает float() в модулях
    return str(value)


def render(config: dict) -> list[str]:
    lines: list[str] = []
    for section, keys in config.items():
        if section not in MAPPING:
            raise SystemExit(f"run_config: неизвестная секция '{section}' (допустимы: {', '.join(MAPPING)})")
        if keys is None:
            continue
        if not isinstance(keys, dict):
            raise SystemExit(f"run_config: секция '{section}' должна быть словарём ключ: значение")
        for key, value in keys.items():
            if key not in MAPPING[section]:
                raise SystemExit(f"run_config: неизвестный ключ '{section}.{key}' "
                                 f"(допустимы: {', '.join(MAPPING[section])})")
            if value is None or (isinstance(value, str) and not value.strip()):
                continue
            text = _fmt(value)
            if "\n" in text:
                raise SystemExit(f"run_config: значение '{section}.{key}' содержит перевод строки")
            lines.append(f"{MAPPING[section][key]}={text}")
    return lines


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("использование: run_config.py <config.yaml>", file=sys.stderr)
        return 2
    path = Path(argv[1])
    config = yaml.safe_load(path.read_text()) or {}
    if not isinstance(config, dict):
        raise SystemExit(f"run_config: {path}: ожидался словарь секций")
    for line in render(config):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
