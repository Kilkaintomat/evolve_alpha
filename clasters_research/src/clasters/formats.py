"""Форматы таблиц и чисел, одинаковые для всех сессий.

Назначение: зафиксировать состав колонок, порядок и точность вывода, чтобы паритет
            1e-12 можно было проверить прямо по CSV, а отчёт печатал единый формат.
Входы:      секции formats и tables из config.json.
Выходы:     kwargs для pandas.to_csv/to_parquet, списки колонок, строки для отчёта.
План:       clasters_research/AGENT_PLAN.md, §4, §8 и §7.3 (сессия S1).
"""
from __future__ import annotations

from typing import Any

TABLES = ("partition_metrics", "rankic_metrics", "method_metrics", "controls_metrics", "discovery_metrics",
          "ari_repeats", "partition_runs", "partition_labels", "gmm_posteriors",
          "cluster_membership", "rankic_daily", "book_daily", "trades")


def columns(cfg: dict[str, Any], table: str) -> list[str]:
    """Замороженный порядок колонок таблицы."""
    if table not in cfg["tables"]:
        raise KeyError(f"нет таблицы {table!r}; известны {sorted(cfg['tables'])}")
    return list(cfg["tables"][table]["columns"])


def table_path(cfg: dict[str, Any], table: str) -> str:
    """Шаблон пути таблицы относительно корня репозитория."""
    return cfg["tables"][table]["path"]


def csv_kwargs(cfg: dict[str, Any]) -> dict[str, Any]:
    """Аргументы pandas.DataFrame.to_csv для машинных таблиц."""
    spec = cfg["formats"]["csv"]
    return {
        "index": bool(spec["index"]),
        "encoding": spec["encoding"],
        "lineterminator": spec.get("newline", "\n"),
        "float_format": spec["float_format"],
        "na_rep": spec.get("na_rep", ""),
    }


def parquet_kwargs(cfg: dict[str, Any]) -> dict[str, Any]:
    """Аргументы pandas.DataFrame.to_parquet для дневных рядов и membership."""
    spec = cfg["formats"]["parquet"]
    return {"engine": spec["engine"], "compression": spec["compression"],
            "index": bool(spec.get("index", False))}


def json_kwargs(cfg: dict[str, Any]) -> dict[str, Any]:
    """Аргументы json.dumps для манифестов и winner_manifest."""
    spec = cfg["formats"]["json"]
    return {"indent": spec["indent"], "ensure_ascii": spec["ensure_ascii"],
            "sort_keys": spec.get("sort_keys", False)}


def decimals(cfg: dict[str, Any], kind: str) -> int:
    """Число знаков после запятой для человекочитаемого вывода."""
    table = cfg["formats"]["display_decimals"]
    if kind not in table:
        raise KeyError(f"нет формата вывода {kind!r}; известны {sorted(table)}")
    return int(table[kind])


def display(cfg: dict[str, Any], kind: str, value: float | None) -> str:
    """Единый человекочитаемый формат числа; None и NaN печатаются как 'NA'."""
    if value is None:
        return "NA"
    if isinstance(value, float) and value != value:
        return "NA"
    return f"{float(value):.{decimals(cfg, kind)}f}"


def check_columns(cfg: dict[str, Any], table: str, got: list[str]) -> list[str]:
    """Расхождения фактических колонок с замороженным составом."""
    want = columns(cfg, table)
    errors = []
    missing = [c for c in want if c not in got]
    extra = [c for c in got if c not in want]
    if missing:
        errors.append(f"{table}: не хватает колонок {missing}")
    if extra:
        errors.append(f"{table}: лишние колонки {extra}")
    if not missing and not extra and list(got) != want:
        errors.append(f"{table}: порядок колонок отличается от замороженного")
    return errors


def na_reasons(cfg: dict[str, Any]) -> list[str]:
    """Разрешённый словарь причин NA (§4: NA получает причину, а не выдумку)."""
    return list(cfg["metrics"]["na_reasons"])


def check_na_reason(cfg: dict[str, Any], reason: str | None) -> list[str]:
    """Проверить, что причина NA взята из словаря."""
    if reason is None or reason == "":
        return []
    return [] if reason in na_reasons(cfg) else [f"неизвестная причина NA: {reason!r}"]
