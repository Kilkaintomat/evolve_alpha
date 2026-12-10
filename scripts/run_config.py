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
import math
import os
import re
from datetime import date
from pathlib import Path

import yaml

# (секция, ключ) -> имя переменной лончера или переменной окружения ALPHA_*.
MAPPING: dict[str, dict[str, str]] = {
    "evolution": {
        "model": "MODEL", "epochs": "EPOCHS", "candidates": "CANDIDATES",
        "parallel": "PARALLEL", "dags": "DAGS", "fitness": "FIT",
        "fitness_book": "FITBOOK", "seeds": "SEEDS", "turnover_penalty": "TURNOVER_PENALTY",
        "init_from": "INIT_FROM", "init_top": "INIT_TOP", "init_by": "INIT_BY",
        "dag_timeout": "ALPHA_DAG_TIMEOUT", "archive_grid": "ALPHA_ARCHIVE_GRID",
        "objective_file": "OBJECTIVE_FILE", "cpus": "CPUS",
        "grid_mode": "GRID_MODE", "random_seed": "RANDOM_SEED", "checkpoint_seconds": "CHECKPOINT_SECONDS",
        "cell_capacity": "CELL_CAPACITY", "cell_max_corr": "CELL_MAX_CORR",
    },
    "data": {
        "contour": "CONTOUR",
        "extra_columns": "EXTRA_COLUMNS",
        "panel_dir": "PANEL_DIR", "fit_exclude": "FIT_EXCLUDE",
        "fit_exclude_embargo": "FIT_EXCLUDE_EMBARGO", "fitness_end": "FITNESS_END",
        "train_end": "ALPHA_TRAIN_END", "val_start": "ALPHA_VAL_START", "val_end": "ALPHA_VAL_END",
        "test_start": "ALPHA_TEST_START", "test_end": "ALPHA_TEST_END", "sim_start": "ALPHA_SIM_START",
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
    "postrun": {"gates": "GATES", "no_postrun": "NO_POSTRUN", "strategy_config": "ALPHA_STRATEGY_CONFIG",
                "portfolio_every_epochs": "PORTFOLIO_EVERY", "portfolio_oos": "PORTFOLIO_OOS",
                "portfolio_weighting": "PORTFOLIO_WEIGHTING"},
    "redis": {"keep_after_run": "KEEP_REDIS"},
    "calendar": {"trade_saturday": "TRADE_SATURDAY", "trade_sunday": "TRADE_SUNDAY", "sunday_metrics": "SUNDAY_METRICS"},
    "costs": {"evaluation": "EVALUATION_COSTS", "reporting": "REPORT_COSTS"},
    "llm": {"base_url": "ALPHA_LLM_BASE_URL", "factory": "ALPHA_LLM_FACTORY", "transport": "ALPHA_LLM_TRANSPORT",
            "api_key_env": "ALPHA_LLM_API_KEY_ENV", "temperature": "ALPHA_LLM_TEMPERATURE",
            "max_tokens": "ALPHA_LLM_MAX_TOKENS", "request_timeout": "ALPHA_LLM_TIMEOUT"},
}

# Bounds apply to YAML values before any shell command or long computation.
# None means no upper bound. bool is deliberately not accepted as int.
NUMBERS = {
    "postrun.portfolio_every_epochs": (int, 1, None),
    "evolution.cell_capacity": (int, 1, 32),
    "evolution.cell_max_corr": (float, 0, 1),
    "evolution.random_seed": (int, 0, 2**32 - 1),
    "evolution.checkpoint_seconds": (int, 10, 3600),
    "evolution.cpus": (int, 1, None),
    "evolution.epochs": (int, 1, None), "evolution.candidates": (int, 1, None),
    "evolution.parallel": (int, 1, None), "evolution.dags": (int, 1, None),
    "evolution.init_top": (int, 1, None), "evolution.init_from": (int, 0, None),
    "evolution.turnover_penalty": (float, 0, None), "evolution.dag_timeout": (int, 1, None),
    "data.fit_exclude_embargo": (int, 0, None),
    "book_fitness.tk_topk": (int, 1, None), "book_fitness.tk_ndrop": (int, 0, None),
    "book_fitness.fee_bps": (float, 0, 10000),
    "universe.min_adv_rub": (float, 0, None), "universe.adv_window": (int, 1, None),
    "universe.min_history_bars": (int, 1, None), "universe.min_traded_frac": (float, 0, 1),
    "universe.max_names": (int, 0, None), "universe.participation": (float, 0, 1),
    "universe.max_weight": (float, 0, 1), "universe.book_capital_rub": (float, 1, None),
    "llm.temperature": (float, 0, 2), "llm.max_tokens": (int, 1, None),
    "llm.request_timeout": (float, 1, None),
}
CHOICES = {
    "postrun.portfolio_weighting": {"topk", "linear_raw"},
    "evolution.grid_mode": {"fixed", "seeds"},
    "data.contour": {"daily", "intraday_hour"},
    "evolution.fitness": {"f1_net_pnl", "f2_ic", "f3_icir", "f4_ricir", "f5_martin", "custom"},
    "costs.evaluation": {"net", "gross"}, "costs.reporting": {"net", "gross", "both"},
    "evolution.fitness_book": {"b1", "b2"}, "evolution.init_by": {"fitness", "stage2"},
    "postrun.gates": {"research_relaxed", "paper_strict", "ensemble", "strong"},
}
BOOLS = {"postrun.portfolio_oos", "calendar.trade_saturday", "calendar.trade_sunday", "calendar.sunday_metrics", "postrun.no_postrun", "redis.keep_after_run"}


def normalize(config):
    """Public neutral names -> unchanged engine/archive compatibility fields."""
    import copy
    config = copy.deepcopy(config)
    def move(mapping, new, old):
        if new not in mapping:
            return
        if old in mapping and mapping[old] != mapping[new]:
            raise SystemExit(f"run_config: conflicting aliases {new} and {old}")
        mapping[old] = mapping.pop(new)
    move(config, "evaluation_book", "book_fitness")
    evolution = config.get("evolution") or {}
    if isinstance(evolution, dict):
        move(evolution, "objective", "fitness")
        move(evolution, "evaluation_book", "fitness_book")
        if evolution.get("init_by") == "objective":
            evolution["init_by"] = "fitness"
    data = config.get("data") or {}
    if isinstance(data, dict):
        move(data, "evaluation_end", "fitness_end")
    return config


def validate_value(key: str, value) -> None:
    def bad(message):
        raise SystemExit(f"run_config: {key}: {message}; получено {value!r}")
    if key in NUMBERS:
        typ, lo, hi = NUMBERS[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or (typ is int and not isinstance(value, int)):
            bad("ожидалось " + ("целое число" if typ is int else "число"))
        if not math.isfinite(value) or value < lo or (hi is not None and value > hi):
            bad(f"допустимый диапазон [{lo}, {hi if hi is not None else '+∞'}]")
    elif key in BOOLS:
        if not isinstance(value, bool):
            bad("ожидалось true или false без кавычек")
    elif key == "evolution.archive_grid":
        if not isinstance(value, list) or len(value) != 3 or any(type(x) is not int or not 1 <= x <= 100 for x in value) or math.prod(value) > 100000:
            bad("ожидались три целых [1,100], произведение <= 100000")
    elif not isinstance(value, str):
        bad("ожидалась строка (даты пишите в кавычках)")
    if key in CHOICES and value not in CHOICES[key]:
        bad("допустимы: " + ", ".join(sorted(CHOICES[key])))
    if key == "evolution.cell_max_corr" and value == 0:
        bad("порог должен быть > 0")
    if key.startswith("data.") and key.split(".")[1] in {"fitness_end", "train_end", "val_start", "val_end", "test_start", "test_end", "sim_start"}:
        if key == "data.fitness_end" and value.lower() == "none":
            return
        try:
            date.fromisoformat(value)
        except (TypeError, ValueError):
            bad("ожидалась дата YYYY-MM-DD")
    if isinstance(value, str) and any(c in value for c in "\n\r\x00"):
        bad("переводы строк и нулевой байт запрещены")
    if key == "evolution.seeds" and not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        bad("имя каталога пула: буквы, цифры, _ и -")
    if key == "llm.api_key_env" and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        bad("ожидалось имя переменной окружения")
    if key in {"llm.factory", "llm.transport"} and not re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*:[A-Za-z_]\w*", value):
        bad("ожидалось package.module:function")
    if key == "llm.base_url" and not value.startswith(("http://", "https://")):
        bad("ожидался http(s) адрес API")


def validate_relations(config: dict) -> None:
    b = config.get("book_fitness") or {}
    if b.get("tk_ndrop", 1) > b.get("tk_topk", 10):
        raise SystemExit("run_config: book_fitness.tk_ndrop не может превышать tk_topk")
    llm = config.get("llm") or {}
    if llm.get("factory") and llm.get("transport"):
        raise SystemExit("run_config: choose llm.factory or llm.transport")
    e = config.get("evolution") or {}
    if math.prod(e.get("archive_grid") or [8, 10, 6]) * (e.get("cell_capacity") or 1) > 100000:
        raise SystemExit("run_config: archive_grid × cell_capacity must be <= 100000 slots")
    if e.get("fitness_book") == "b2" and e.get("fitness", "f2_ic") not in {"f1_net_pnl", "f5_martin", "custom"}:
        raise SystemExit("run_config: fitness_book=b2 применяется только к f1_net_pnl, f5_martin и custom")
    d = config.get("data") or {}
    bounds = [d.get(k) or default for k, default in (
        ("sim_start", "2014-01-01"), ("train_end", "2022-12-31"),
        ("val_start", "2023-01-01"), ("val_end", "2024-12-31"),
        ("test_start", "2025-01-01"), ("test_end", "2026-12-31"))]
    if not (bounds[0] < bounds[1] < bounds[2] <= bounds[3] < bounds[4] <= bounds[5]):
        raise SystemExit("run_config: периоды должны идти sim_start < train_end < val_start <= val_end < test_start <= test_end")


def _fmt(value) -> str:
    if isinstance(value, list):
        return "[" + ",".join(map(str, value)) + "]"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float) and value.is_integer() and abs(value) >= 1e6:
        return f"{value:.0f}"          # 1.0e6 -> 1000000, как читает float() в модулях
    return str(value)


def render(config: dict) -> list[str]:
    config = normalize(config)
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
            validate_value(f"{section}.{key}", value)
            text = _fmt(value)
            if "\n" in text:
                raise SystemExit(f"run_config: значение '{section}.{key}' содержит перевод строки")
            lines.append(f"{MAPPING[section][key]}={text}")
    validate_relations(config)
    return lines


def read_config(path: str | Path) -> dict:
    config = yaml.safe_load(Path(path).read_text()) or {}
    if not isinstance(config, dict):
        raise SystemExit(f"run_config: {path}: ожидался словарь секций")
    render(config)
    return normalize(config)


def apply_environment(config: dict) -> None:
    """Apply before importing foundation/validate; used by smoke and preflight."""
    config = normalize(config)
    contour = (config.get("data") or {}).get("contour")
    if contour:
        os.environ["ALPHA_EVAL_RESAMPLE"] = "1h" if contour == "intraday_hour" else "1d"
        os.environ["ALPHA_EVAL_LAG"] = "decide_t_trade_t1_open" if contour == "intraday_hour" else "decide_t_trade_t1_close"
        os.environ["ALPHA_ANNUAL_BARS"] = "2458" if contour == "intraday_hour" else "252"
        if contour == "intraday_hour":
            os.environ.setdefault("ALPHA_B2_TOPK", "3")
            os.environ.setdefault("ALPHA_B2_NDROP", "2")
    aliases = {"FIT": "ALPHA_FITNESS_METRIC", "FITBOOK": "ALPHA_FITNESS_BOOK",
               "PANEL_DIR": "ALPHA_PANEL_DIR", "FITNESS_END": "ALPHA_FITNESS_END",
               "TURNOVER_PENALTY": "ALPHA_TURNOVER_PENALTY",
               "FIT_EXCLUDE": "ALPHA_FIT_EXCLUDE", "FIT_EXCLUDE_EMBARGO": "ALPHA_FIT_EXCLUDE_EMBARGO",
               "TRADE_SATURDAY": "ALPHA_TRADE_SATURDAY", "TRADE_SUNDAY": "ALPHA_TRADE_SUNDAY", "SUNDAY_METRICS": "ALPHA_SUNDAY_METRICS",
               "MODEL": "ALPHA_LLM_MODEL", "OBJECTIVE_FILE": "ALPHA_OBJECTIVE_FILE",
               "EVALUATION_COSTS": "ALPHA_EVALUATION_COSTS", "REPORT_COSTS": "ALPHA_REPORT_COSTS",
               "EXTRA_COLUMNS": "ALPHA_PANEL_EXTRA_PREFIX",
               "CELL_CAPACITY": "ALPHA_CELL_CAPACITY", "CELL_MAX_CORR": "ALPHA_CELL_MAX_CORR"}
    for line in render(config):
        k, _, v = line.partition("=")
        env = k if k.startswith("ALPHA_") else aliases.get(k)
        if env:
            os.environ[env] = v
    d = config.get("data") or {}
    if not d.get("fit_exclude"):
        os.environ.pop("ALPHA_FIT_EXCLUDE", None)
        os.environ["ALPHA_FIT_EXCLUDE_EMBARGO"] = "0"
    elif Path(d["fit_exclude"]).is_file():
        import json
        os.environ["ALPHA_FIT_EXCLUDE"] = json.loads(Path(d["fit_exclude"]).read_text())["alpha_fit_exclude"]
    if os.environ.get("ALPHA_FITNESS_END", "").lower() == "none":
        os.environ["ALPHA_FITNESS_END"] = ""


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("использование: run_config.py <config.yaml>", file=sys.stderr)
        return 2
    path = Path(argv[1])
    config = read_config(path)
    for line in render(config):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
