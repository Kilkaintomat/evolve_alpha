"""Контрактный слой исследования кластеризации факторов.

Назначение: общие для всех сессий примитивы — границы записи, конфигурация, сетка
            конфигураций, паспорт прогона и форматы таблиц.
Входы:      clasters_research/config.json и схемы из clasters_research/schemas/.
Выходы:     проверенные пути, списки клеток, заготовки манифеста, описания таблиц.
План:       clasters_research/AGENT_PLAN.md (единственный обязательный контекст).

Модули S1 (`config`, `grid`, `manifest`, `formats`, `paths`) безопасны для `list` и
ничего не вычисляют. Тяжёлые S2-модули импортируются только явной пользовательской
командой `run.py preflight`. Модули кластеризации — общий `partitions`, методы S3
(`average`, `kmedoids`), методы S4 (`kmeans`, `gmm`) и методы S5 (`spectral` основной
решётки плюс discovery-трек `hdbscan` и `affinity_propagation` на общем результате
`discovery`) — плюс запись `partition_io` считают разбиения и тоже импортируются
только вычислительной командой пользователя.

Модули S9 (`run_store`, `orchestrator`) держат слой хранения прогона и оркестрацию.
`run_store` намеренно не импортирует numpy и pandas на верхнем уровне: команда
`status` обязана читать только манифесты и метаданные атомов.
"""
from __future__ import annotations

__all__ = ["affinity_propagation", "average", "cache", "config", "data", "discovery",
           "formats", "geometry", "gmm", "grid", "hdbscan", "kmeans", "kmedoids",
           "manifest", "orchestrator", "partition_io", "partitions", "paths",
           "run_store", "s2", "s7", "s7_composite", "s7_context", "s7_rankic",
           "s7_representatives", "spectral"]

SESSION_CONTRACT = "S9"
PLAN_PATH = "clasters_research/AGENT_PLAN.md"
