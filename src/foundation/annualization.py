"""Число баров в году для аннуализации метрик, единое для всего контура.

Дневной контур: 252 (дефолт). Контур intraday_hour: лончер выставляет
ALPHA_ANNUAL_BARS=2458 (среднее число часовых баров основной сессии в год на
FIT-спане 2014-2022, печатает scripts/build_panel_hourly.py). Константа читается
на импорте, как и остальные ALPHA_*-переменные foundation: менять её после
старта процесса нельзя.
"""
from __future__ import annotations

import os

ANNUAL_BARS = float(os.environ.get("ALPHA_ANNUAL_BARS", "252"))
