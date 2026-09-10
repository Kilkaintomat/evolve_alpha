"""Длина скользящих окон в исходнике фактора: разбор синтаксического дерева.

ЗАЧЕМ. Окно в формуле записано числом БАРОВ, и на часовой сетке смысл этого числа
меняется: 2458 баров это год, 250 — пять недель. Модель, которой сказано «окна считаются
в барах», свободно пишет TS_MEAN(x, 5000), и такой фактор выглядит устойчивым по
построению — он почти не меняется, ранговая автокорреляция у него под единицу, гейт
стабильности он проходит, а обучающая история при этом съедена окном целиком: на спане
2013-2022 (24 365 часовых баров) окно в 5000 баров оставляет четыре независимых
наблюдения.

Модуль считает МАКСИМАЛЬНОЕ окно, встречающееся в коде, тем же разбором, что и сборка
часового пула семян (scripts/build_seed_pool_hourly.py импортирует эту же таблицу):
у каждой известной операции объявлено, какой по счёту аргумент является окном.
Величина идёт в отчёт стадии 2 как диагностика и, если объявлен потолок, в допуск.

Чего модуль НЕ делает: не считает окна, заданные переменной или выражением
(TS_MEAN(x, n) при n = 20 * k). Такие случаи возвращаются как «неизвестно» и потолком не
режутся — гейт обязан отсекать по измеренному, а не по догадке.
"""
from __future__ import annotations

import ast

# Позиция аргумента-окна: имя операции -> индекс среди позиционных аргументов.
# Сверено по сигнатурам src/alpha_factors/helper.py и src/seed_pools/ops.py.
WINDOW_ARG: dict[str, int] = {
    "TS_MEAN": 1, "TS_STD": 1, "TS_SKEW": 1, "TS_MAX": 1, "TS_MIN": 1, "TS_SUM": 1,
    "TS_RANK": 1, "TS_ARGMAX": 1, "TS_ARGMIN": 1, "EMA": 1, "DELTA": 1, "SHIFT": 1,
    "DECAYLINEAR": 1,
    "REGBETA": 2, "CORR": 2, "TS_CORR": 2,
    "PRODUCT": 1, "SLOPE_T": 1, "RSQUARE_T": 1, "RESI_T": 1, "QUANTILE": 1,
    "IMAX": 1, "IMIN": 1, "HIGHDAY": 1, "LOWDAY": 1, "WMA_CN": 1, "COUNT": 1,
    # SMA_CN(x, n, m): n окно, m коэффициент сглаживания — величина безразмерная.
    "SMA_CN": 1,
    "COVARIANCE": 2, "SUMIF": 2, "REGRESI": 2,
}

# Методы pandas, вызываемые напрямую: позиционный индекс окна и имена ключевых аргументов.
PANDAS_ARG: dict[str, int] = {"rolling": 0, "shift": 0, "diff": 0, "pct_change": 0}
PANDAS_KW: dict[str, tuple[str, ...]] = {
    "rolling": ("window", "min_periods"),
    "ewm": ("span", "halflife", "com"),
    "shift": ("periods",),
    "diff": ("periods",),
    "pct_change": ("periods",),
}


def _call_name(node: ast.Call) -> str:
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def _int_literal(node: ast.AST) -> bool:
    return (isinstance(node, ast.Constant) and isinstance(node.value, int)
            and not isinstance(node.value, bool))


def window_literals(code: str) -> list[int]:
    """Все окна-литералы исходника. Пустой список = окон нет либо код не разбирается."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    out: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_name(node)
        idx = WINDOW_ARG.get(name, PANDAS_ARG.get(name) if name in PANDAS_KW else None)
        if idx is not None and len(node.args) > idx and _int_literal(node.args[idx]):
            out.append(abs(int(node.args[idx].value)))       # type: ignore[union-attr]
        for kw in node.keywords:
            if kw.arg and kw.arg in PANDAS_KW.get(name, ()) and _int_literal(kw.value):
                out.append(abs(int(kw.value.value)))          # type: ignore[union-attr]
    return out


def max_window_bars(code: str) -> int:
    """Самое длинное окно-литерал в барах; 0 если окон в коде нет."""
    lits = window_literals(code)
    return max(lits) if lits else 0
