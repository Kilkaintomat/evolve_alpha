"""Сетка конфигураций: 90 основных клеток, 30 разбиений, контроли и discovery-сетки.

Назначение: единственный генератор config_id/partition_id/discovery_id и фильтров CLI.
Входы:      словарь config.json (оси, discovery-сетки, шаблоны идентификаторов).
Выходы:     детерминированные списки клеток в виде словарей и их идентификаторы.
План:       clasters_research/AGENT_PLAN.md, §3.1, §3.5 и §8.
"""
from __future__ import annotations

from typing import Any, Iterable

MAIN_ALGORITHMS = ("average", "kmeans", "kmedoids", "spectral", "gmm")
DISCOVERY_ALGORITHMS = ("hdbscan", "affinity_propagation")


# ---------------------------------------------------------------------------
# идентификаторы
# ---------------------------------------------------------------------------

def config_id(algorithm: str, representative: str, k: int) -> str:
    """`{algorithm}__{representative}__K{k}` — ключ строки method_metrics.csv."""
    return f"{algorithm}__{representative}__K{k}"


def partition_id(algorithm: str, k: int) -> str:
    """`{algorithm}__K{k}` — ключ разбиения, общего для трёх представителей."""
    return f"{algorithm}__K{k}"


def discovery_id(algorithm: str, params: dict[str, Any]) -> str:
    """Идентификатор клетки discovery: переменное K в имени не участвует."""
    if algorithm == "hdbscan":
        return (f"hdbscan__mcs{int(params['min_cluster_size'])}"
                f"_ms{int(params['min_samples'])}")
    if algorithm == "affinity_propagation":
        pq = int(round(float(params["preference_quantile"]) * 100))
        damping = int(round(float(params["damping"]) * 100))
        return f"affinity_propagation__pq{pq:03d}_d{damping:03d}"
    raise KeyError(f"неизвестный discovery-алгоритм {algorithm!r}")


def parse_config_id(value: str) -> dict[str, Any]:
    """Разобрать config_id обратно в оси; ValueError при неверном формате."""
    parts = value.split("__")
    if len(parts) != 3 or not parts[2].startswith("K"):
        raise ValueError(f"не config_id: {value!r}")
    return {"algorithm": parts[0], "representative": parts[1], "k": int(parts[2][1:])}


# ---------------------------------------------------------------------------
# основная решётка
# ---------------------------------------------------------------------------

def partitions(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """30 разбиений (algorithm, K) в порядке осей конфигурации."""
    axes = cfg["axes"]
    return [
        {"partition_id": partition_id(algorithm, k), "algorithm": algorithm, "k": k}
        for algorithm in axes["algorithm"]
        for k in axes["k"]
    ]


def main_cells(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """90 клеток основной решётки в порядке algorithm x K x representative."""
    axes = cfg["axes"]
    cells = []
    for algorithm in axes["algorithm"]:
        for k in axes["k"]:
            for representative in axes["representative"]:
                cells.append({
                    "config_id": config_id(algorithm, representative, k),
                    "partition_id": partition_id(algorithm, k),
                    "algorithm": algorithm,
                    "representative": representative,
                    "k": k,
                })
    return cells


# ---------------------------------------------------------------------------
# контроли вне решётки (дизайн B)
# ---------------------------------------------------------------------------

def identity_control(cfg: dict[str, Any]) -> dict[str, Any]:
    """Единственная строка identity-контроля strong_K263 (§3.1, решение Q7).

    Контроль общий для всех алгоритмов и представителей: при K, равном числу точек,
    каждый кластер — один фактор. Дубликаты по осям создавать запрещено.
    """
    control = cfg["controls"]["strong_k263_identity"]
    return {
        "row_id": "strong_K263_equal_rank",
        "set_id": control["set_id"],
        "role": control["role"],
        "universe": "strong",
        "k": control["k"],
        "n_factors": control["n"],
        "algorithm": None,
        "representative": None,
        "in_factorial_grid": False,
    }


def control_rows(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Строки controls_metrics.csv: два benchmark в зафиксированном порядке."""
    base = cfg["controls"]["base_k347"]
    identity = identity_control(cfg)
    rows = [
        {"row_id": "base_K347_equal_rank", "set_id": "full_K347", "role": base["role"],
         "universe": "base", "k": base["n"], "n_factors": base["n"],
         "algorithm": None, "representative": None, "in_factorial_grid": False},
        identity,
    ]
    declared = [item["id"] for item in cfg["controls"]["benchmarks"]["items"]]
    if [row["row_id"] for row in rows] != declared:
        raise ValueError(f"строки контролей {[r['row_id'] for r in rows]} расходятся "
                         f"с controls.benchmarks.items {declared}")
    return rows


def external_null_k(cfg: dict[str, Any], k: int) -> int | None:
    """K внешнего нуля exp33 для уровня `k`, либо None, если нуля нет.

    Правило Q7: random-набор берётся только при точном совпадении K. Подставлять
    соседний уровень (например 260 вместо 263) запрещено.
    """
    null = cfg["controls"]["external_null"]
    return k if k in null["exp33_k_levels"] else None


# ---------------------------------------------------------------------------
# discovery
# ---------------------------------------------------------------------------

def discovery_params(cfg: dict[str, Any],
                     algorithm: str | None = None) -> list[dict[str, Any]]:
    """39 клеток параметров discovery: 24 HDBSCAN и 15 Affinity Propagation."""
    out: list[dict[str, Any]] = []
    names = (algorithm,) if algorithm else DISCOVERY_ALGORITHMS
    for name in names:
        if name not in DISCOVERY_ALGORITHMS:
            raise KeyError(f"неизвестный discovery-алгоритм {name!r}")
        grid = cfg["discovery"][name]["grid"]
        if name == "hdbscan":
            for mcs in grid["min_cluster_size"]:
                for ms in grid["min_samples"]:
                    params = {"min_cluster_size": mcs, "min_samples": ms}
                    out.append({"algorithm": name, "params": params,
                                "discovery_id": discovery_id(name, params)})
        else:
            for pq in grid["preference_quantile"]:
                for damping in grid["damping"]:
                    params = {"preference_quantile": pq, "damping": damping}
                    out.append({"algorithm": name, "params": params,
                                "discovery_id": discovery_id(name, params)})
    return out


def discovery_cells(cfg: dict[str, Any],
                    algorithm: str | None = None) -> list[dict[str, Any]]:
    """117 строк discovery-метрик: каждая клетка параметров x три представителя."""
    out = []
    for cell in discovery_params(cfg, algorithm):
        for representative in cfg["discovery"]["representatives"]:
            out.append({**cell, "representative": representative,
                        "row_id": f"{cell['discovery_id']}__{representative}"})
    return out


# ---------------------------------------------------------------------------
# фильтры CLI
# ---------------------------------------------------------------------------

def filter_cells(cells: Iterable[dict[str, Any]], *, algorithm: str | None = None,
                 k: int | None = None, representative: str | None = None) -> list[dict[str, Any]]:
    """Отбор клеток по явно заданным осям (§6: неявного «все алгоритмы» нет)."""
    out = []
    for cell in cells:
        if algorithm is not None and cell.get("algorithm") != algorithm:
            continue
        if k is not None and cell.get("k") != k:
            continue
        if representative is not None and cell.get("representative") != representative:
            continue
        out.append(cell)
    return out


def sort_key(cell: dict[str, Any]) -> tuple[str, int, str]:
    """Детерминированный порядок вывода: алгоритм, K по возрастанию, представитель."""
    return (str(cell.get("algorithm", "")), int(cell.get("k", 0)),
            str(cell.get("representative", "")))


def heatmap_k_order(cfg: dict[str, Any]) -> list[int]:
    """Порядок столбцов heatmap (§8.4): K по возрастанию."""
    return sorted(cfg["axes"]["k"])


def check_grid(cfg: dict[str, Any]) -> list[str]:
    """Сверить фактические размеры сетки с числами из config.json."""
    errors = []
    cells = main_cells(cfg)
    ids = [cell["config_id"] for cell in cells]
    if len(ids) != cfg["axes"]["expected_main_cells"]:
        errors.append(f"клеток {len(ids)}, ожидалось {cfg['axes']['expected_main_cells']}")
    if len(set(ids)) != len(ids):
        errors.append("config_id не уникальны")
    parts = partitions(cfg)
    if len(parts) != cfg["axes"]["expected_partitions"]:
        errors.append(f"разбиений {len(parts)}, ожидалось {cfg['axes']['expected_partitions']}")
    if len({p["partition_id"] for p in parts}) != len(parts):
        errors.append("partition_id не уникальны")

    # identity-уровень не имеет права попасть в решётку ни одной клеткой (решение Q7)
    k_identity = cfg["axes"]["k_identity"]
    duplicates = [cell["config_id"] for cell in cells if cell["k"] == k_identity]
    if duplicates:
        errors.append(f"identity-уровень K={k_identity} попал в решётку "
                      f"{len(duplicates)} клетками: {duplicates[:3]}...")
    try:
        ctrl_rows = control_rows(cfg)
    except ValueError as exc:
        errors.append(str(exc))
    else:
        spec = cfg["tables"]["controls_metrics"]
        if len(ctrl_rows) != spec["expected_rows"]:
            errors.append(f"строк контролей {len(ctrl_rows)}, ожидалось {spec['expected_rows']}")
        if [row["row_id"] for row in ctrl_rows] != spec["expected_row_ids"]:
            errors.append("row_id контролей расходятся с tables.controls_metrics")
    params = discovery_params(cfg)
    if len(params) != cfg["discovery"]["expected_param_cells"]:
        errors.append(f"discovery-клеток {len(params)}, "
                      f"ожидалось {cfg['discovery']['expected_param_cells']}")
    if len({p["discovery_id"] for p in params}) != len(params):
        errors.append("discovery_id не уникальны")
    rows = discovery_cells(cfg)
    if len(rows) != cfg["discovery"]["expected_metric_rows"]:
        errors.append(f"discovery-строк {len(rows)}, "
                      f"ожидалось {cfg['discovery']['expected_metric_rows']}")
    pattern = cfg["formats"]["config_id_pattern"]
    sample = cells[0]
    formatted = pattern.format(algorithm=sample["algorithm"],
                               representative=sample["representative"], k=sample["k"])
    if formatted != sample["config_id"]:
        errors.append(f"шаблон config_id_pattern даёт {formatted}, "
                      f"генератор — {sample['config_id']}")
    return errors
