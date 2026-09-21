"""Загрузка и проверка замороженного config.json.

Назначение: единственный вход к параметрам дизайна плюс проверки схемы и смысловых
            инвариантов (90 клеток, вход strong, правила порогов, полосы PASS/WARN/BLOCKED,
            локальные пути, наличие provenance).
Входы:      clasters_research/config.json, clasters_research/schemas/*.json.
Выходы:     словарь конфигурации, sha256 файла, списки ошибок проверки.
План:       clasters_research/AGENT_PLAN.md, §3-§6 и §7.3 (сессия S1).
"""
from __future__ import annotations

import hashlib
import json
import sys
from typing import Any

from . import paths

_MISSING = object()

#: машинный eps float64; тот же, что numpy.finfo(numpy.float64).eps, но без импорта numpy
EPS_FLOAT64 = sys.float_info.epsilon

#: относительный допуск сверки материализованных значений правил с самими правилами
_RULE_REL_TOL = 1e-12


def _close(got: float, want: float, *, rel: float = _RULE_REL_TOL) -> bool:
    """Относительное сравнение двух положительных чисел."""
    scale = max(abs(got), abs(want), 1e-300)
    return abs(got - want) <= rel * scale


SCHEMAS = {
    "config": paths.SCHEMA_DIR / "config.schema.json",
    "run_manifest": paths.SCHEMA_DIR / "run_manifest.schema.json",
    "geometry_manifest": paths.SCHEMA_DIR / "geometry_manifest.schema.json",
    "ari_data_manifest": paths.SCHEMA_DIR / "ari_data_manifest.schema.json",
}


# ---------------------------------------------------------------------------
# чтение
# ---------------------------------------------------------------------------

def raw_bytes(path=None) -> bytes:
    """Сырые байты config.json — по ним считается sha256 для манифеста."""
    return paths.guard_read(path or paths.CONFIG).read_bytes()


def load(path=None) -> dict[str, Any]:
    """Прочитать config.json. Ничего не вычисляет и не читает parquet."""
    return json.loads(raw_bytes(path).decode("utf-8"))


def sha256(path=None) -> str:
    """sha256 файла конфигурации целиком."""
    return hashlib.sha256(raw_bytes(path)).hexdigest()


def sha8(path=None) -> str:
    """Первые восемь символов sha256 — часть run_id."""
    return sha256(path)[:8]


def load_schema(name: str) -> dict[str, Any]:
    """Схема config или run_manifest из clasters_research/schemas/."""
    if name not in SCHEMAS:
        raise KeyError(f"нет схемы {name!r}; известны {sorted(SCHEMAS)}")
    return json.loads(paths.guard_read(SCHEMAS[name]).read_text(encoding="utf-8"))


def dotted(cfg: dict[str, Any], path: str) -> Any:
    """Значение по точечному пути ('methods.gmm.params.reg_covar') или _MISSING."""
    node: Any = cfg
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return _MISSING
        node = node[part]
    return node


# ---------------------------------------------------------------------------
# проверка схемой
# ---------------------------------------------------------------------------

def jsonschema_available() -> bool:
    """Есть ли jsonschema в окружении: без него проверка схемой пропускается."""
    try:
        import jsonschema  # noqa: F401
    except ImportError:
        return False
    return True


def schema_errors(instance: dict[str, Any], schema_name: str) -> list[str]:
    """Ошибки проверки схемой; пустой список также при отсутствии jsonschema."""
    if not jsonschema_available():
        return []
    import jsonschema

    schema = load_schema(schema_name)
    validator = jsonschema.Draft202012Validator(schema)
    out = []
    for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path)):
        where = ".".join(str(p) for p in err.absolute_path) or "<root>"
        out.append(f"схема {schema_name}: {where}: {err.message}")
    return out


def validate_ari_data_manifest(manifest: dict[str, Any]) -> list[str]:
    """Validate the user-produced S6 bootstrap geometry manifest."""
    return schema_errors(manifest, "ari_data_manifest")


# ---------------------------------------------------------------------------
# смысловые инварианты
# ---------------------------------------------------------------------------

def _is_local_relative(value: str) -> bool:
    """Путь в конфигурации обязан быть относительным и не выходить наверх."""
    return not value.startswith("/") and ".." not in value.split("/")


def eigen_rel_tol(n_points: int) -> float:
    """Порог удержания собственных значений: `n * eps` (конвенция matrix_rank/LAPACK).

    Порог численный, а не содержательный: он отделяет значения, неотличимые от нуля в
    float64, а не «неважные» компоненты. Значение пересчитывается по правилу, в
    config.json лежит только справочная материализация для замороженного n.
    """
    return n_points * EPS_FLOAT64


def negative_mass_bound(n_points: int) -> float:
    """Граница PASS для доли отрицательной массы спектра: `n**2 * eps`.

    k_abs = corr**2 положительно полуопределено по теореме Шура, поэтому отрицательных
    собственных значений в точной арифметике нет; граница — худший случай округления
    eigh, нормированный на след.
    """
    return n_points ** 2 * EPS_FLOAT64


def _threshold_rule_errors(cfg: dict[str, Any]) -> list[str]:
    """Материализованные пороги обязаны совпадать с правилами от n и eps."""
    errors: list[str] = []
    emb = cfg["embedding"]
    n = emb["n_points"]

    if not _close(emb["eps_float64"], EPS_FLOAT64, rel=0.0):
        errors.append(f"embedding.eps_float64={emb['eps_float64']!r} не равен машинному "
                      f"eps float64 {EPS_FLOAT64!r}")
    if emb["eigen_rel_tol_rule"] != "n_points * eps_float64":
        errors.append(f"правило порога eigenvalue изменено: {emb['eigen_rel_tol_rule']!r}")
    if "eigen_rel_tol" in emb:
        errors.append("embedding.eigen_rel_tol: фиксированное число заменено правилом, "
                      "ключ обязан быть удалён")
    if "negative_mass_warn_frac" in emb:
        errors.append("embedding.negative_mass_warn_frac: порог заменён выведенной "
                      "границей, ключ обязан быть удалён")
    if not _close(emb["eigen_rel_tol_at_frozen_n"], eigen_rel_tol(n)):
        errors.append(f"embedding.eigen_rel_tol_at_frozen_n={emb['eigen_rel_tol_at_frozen_n']!r} "
                      f"не равен n*eps={eigen_rel_tol(n)!r}")
    if not _close(emb["negative_mass_bound_at_frozen_n"], negative_mass_bound(n)):
        errors.append(f"embedding.negative_mass_bound_at_frozen_n="
                      f"{emb['negative_mass_bound_at_frozen_n']!r} не равен "
                      f"n^2*eps={negative_mass_bound(n)!r}")

    expected = {
        "corr_symmetry": eigen_rel_tol(n),
        "corr_diag": eigen_rel_tol(n),
        "embedding_negative_mass": negative_mass_bound(n),
        "embedding_row_norm": negative_mass_bound(n),
    }
    for name, want in expected.items():
        got = cfg["checks"][name]["pass"].get("value_at_frozen_n")
        if got is None or not _close(float(got), want):
            errors.append(f"checks.{name}.pass.value_at_frozen_n={got!r} расходится с "
                          f"правилом ({want!r})")
    return errors


def _check_band_errors(cfg: dict[str, Any]) -> list[str]:
    """PASS < WARN у каждой проверки; WARN=null означает отсутствие промежуточной полосы."""
    errors: list[str] = []
    checks = cfg["checks"]
    if checks["status_values"] != ["PASS", "WARN", "BLOCKED"]:
        errors.append(f"словарь статусов проверок изменён: {checks['status_values']}")

    for name, spec in checks.items():
        if not isinstance(spec, dict) or "pass" not in spec:
            continue
        warn = spec.get("warn")
        if warn is None:
            if not spec.get("warn_why") and not spec.get("blocked_why"):
                errors.append(f"checks.{name}: warn=null без объяснения "
                              f"(нужен warn_why или blocked_why)")
            continue
        low = spec["pass"].get("value_at_frozen_n", spec["pass"].get("value"))
        high = warn.get("value")
        if isinstance(low, (int, float)) and isinstance(high, (int, float)):
            if not low < high:
                errors.append(f"checks.{name}: граница PASS {low!r} не меньше "
                              f"границы WARN {high!r}")

    for name in ("kmeans_convergence", "gmm_convergence", "gmm_degeneracy"):
        spec = checks[name]
        if spec["blocked"] is not None:
            errors.append(f"checks.{name}: несходимость KMeans/GMM и вырождение GMM "
                          "показываются как WARN и не блокируют")
        if not spec.get("forbidden"):
            errors.append(f"checks.{name}: не записан запрет менять параметры постфактум")
    return errors


def _tie_errors(cfg: dict[str, Any]) -> list[str]:
    """Дубликат композита, совпадение метрики и статистическая ничья — три разных механизма."""
    errors: list[str] = []
    level2 = cfg["metrics"]["level2"]
    duplicate = level2["composite_duplicate"]
    metric_tie = level2["metric_tie"]
    stat = level2["statistical_tie"]

    if not _close(metric_tie["tol"], cfg["tolerances"]["winner_tie_abs_tol"], rel=0.0):
        errors.append("metrics.level2.metric_tie.tol расходится с "
                      "tolerances.winner_tie_abs_tol")
    if not _close(duplicate["tol"],
                  cfg["tolerances"]["composite_score_grid_max_abs_delta"], rel=0.0):
        errors.append("metrics.level2.composite_duplicate.tol расходится с "
                      "tolerances.composite_score_grid_max_abs_delta")
    if duplicate["field"] != "numeric_duplicate_of":
        errors.append("дубликат обязан выставляться в колонке numeric_duplicate_of")
    if "score" not in duplicate["rule"]:
        errors.append("дубликат композита обязан определяться по матрице скоров, "
                      "а не по значению метрики")
    if "mean_rankic" in duplicate["rule"]:
        errors.append("metrics.level2.composite_duplicate.rule ссылается на mean_rankic: "
                      "равенство метрики не доказывает равенства композитов")
    if metric_tie["field"] == duplicate["field"]:
        errors.append("metric_tie и composite_duplicate не могут писать в одну колонку")
    if stat.get("not_a_selection_criterion") is not True:
        errors.append("статистическая ничья не может быть критерием отбора")
    if "bootstrap" not in stat["rule"]:
        errors.append("статистическая ничья обязана определяться бутстрапом разности")

    diff = cfg["bootstrap"]["rankic_diff"]
    ci = cfg["bootstrap"]["rankic_ci"]
    if diff["reuses_block_index_matrix_of"] != "rankic_ci":
        errors.append("bootstrap.rankic_diff обязан переиспользовать блочные индексы "
                      "rankic_ci, иначе бутстрап не парный")
    for key in ("block_bars", "n_boot", "seed", "ci"):
        if diff[key] != ci[key]:
            errors.append(f"bootstrap.rankic_diff.{key}={diff[key]!r} расходится с "
                          f"rankic_ci.{key}={ci[key]!r}: розыгрыш перестаёт быть общим")
    return errors


def _method_contract_errors(cfg: dict[str, Any]) -> list[str]:
    """Контракт методов и интерфейса разбиений, замороженный в S2.5 (§3.4, §7.3)."""
    errors: list[str] = []
    methods = cfg["methods"]
    shared = methods["shared"]
    algorithms = list(cfg["axes"]["algorithm"])

    for name in algorithms:
        method = methods.get(name)
        if method is None:
            continue
        family = method.get("family")

        if family == "prototype":
            params = method["params"]
            if method.get("build_phase") is not False:
                errors.append(f"methods.{name}: фаза BUILD детерминирована, поэтому "
                              f"build_phase обязан быть false при мультистарте")
            if "PCG64" not in str(params.get("rng", "")):
                errors.append(f"methods.{name}.params.rng обязан явно называть генератор: "
                              f"RandomState и default_rng дают разные медоиды при том же seed")
            full_rule = str(method.get("canonical_rule_full", ""))
            for token in ("objective", "seed", "medoid"):
                if token not in full_rule:
                    errors.append(f"methods.{name}.canonical_rule_full не описывает "
                                  f"тай-брейк по {token}")
            if "медоид" not in str(method.get("assignment_tie_break", "")):
                errors.append(f"methods.{name}.assignment_tie_break обязан закреплять "
                              f"принадлежность медоида собственному кластеру (гарантия exact-K)")

        if family == "hierarchical":
            params = method["params"]
            if params.get("compute_distances") is not True:
                errors.append(f"methods.{name}: без compute_distances=true sklearn не создаёт "
                              f"distances_, и native_objective недостижим")
            if params.get("compute_full_tree") is not True:
                errors.append(f"methods.{name}: при K >= max(100, 0.02*n) эвристика 'auto' "
                              f"уводит в неподдержанную ветку частичного дерева")
            if method.get("native_objective") == "merge_height_at_cut":
                errors.append(f"methods.{name}.native_objective двусмысленно: непонятно, "
                              f"последнее выполненное слияние или первое невыполненное")
            if "distances_" not in str(method.get("native_objective_definition", "")):
                errors.append(f"methods.{name}.native_objective_definition обязан задавать "
                              f"величину формулой по distances_")

        if str(method.get("exact_k_guarantee", "")).startswith("by_construction") and \
                name not in shared["exact_k_by_construction"]:
            errors.append(f"methods.{name} объявляет exact-K по построению, но не указан "
                          f"в methods.shared.exact_k_by_construction")

    by_construction = set(shared["exact_k_by_construction"])
    runtime_gate = set(shared["exact_k_runtime_gate"])
    if by_construction & runtime_gate:
        errors.append(f"методы {sorted(by_construction & runtime_gate)} одновременно "
                      f"объявлены by_construction и runtime-гейтом exact_k")
    if by_construction | runtime_gate != set(algorithms):
        errors.append("methods.shared: exact_k_by_construction и exact_k_runtime_gate "
                      "обязаны в сумме покрывать все алгоритмы оси")

    interface = shared["partition_interface"]
    for field in ("seed", "labels", "objective", "converged"):
        if field not in interface["partition_run_fields"]:
            errors.append(f"partition_interface.partition_run_fields: нет поля {field!r}")
    if "runs" not in interface["partition_result_fields"]:
        errors.append("partition_interface: результат обязан хранить все прогоны (поле runs), "
                      "иначе ARI_seed потребует повторной кластеризации")
    for table in ("partition_runs", "partition_labels"):
        if table not in cfg["tables"]:
            errors.append(f"tables.{table} отсутствует, хотя интерфейс разбиений его требует")
        elif "seed" not in cfg["tables"][table]["columns"]:
            errors.append(f"tables.{table}: нет колонки seed, прогоны сидов неразличимы")
        file_name = cfg["tables"].get(table, {}).get("path", "").rsplit("/", 1)[-1]
        if file_name and file_name not in cfg["outputs"]["run_files"]:
            errors.append(f"outputs.run_files: нет {file_name}")
    return errors


def _ari_data_errors(cfg: dict[str, Any]) -> list[str]:
    """Розыгрыш ARI_data общий для всех методов, поэтому он описан целиком (§4)."""
    errors: list[str] = []
    ari = cfg["bootstrap"]["ari_data"]
    seeds = cfg["bootstrap"]["ari_seed"]["seeds"]

    if ari["seed"] == cfg["bootstrap"]["rankic_ci"]["seed"]:
        errors.append("bootstrap.ari_data.seed совпал с rankic_ci.seed: розыгрыши разные "
                      "и не должны быть связаны общим сидом")
    draw = str(ari["draw"])
    for token in (f"n={cfg['windows']['fit']['expected_bars']}",
                  f"block={ari['block_bars']}",
                  f"n_boot={ari['n_repeat']}",
                  f"seed={ari['seed']}"):
        if token not in draw:
            errors.append(f"bootstrap.ari_data.draw не содержит {token}: строка розыгрыша "
                          f"разошлась с параметрами")
    cache = ari["cache"]
    joined_key = " ".join(cache["key_inputs"])
    for token in ("cache_key", "dates_sha256", "bootstrap.ari_data"):
        if token not in joined_key:
            errors.append(f"bootstrap.ari_data.cache.key_inputs: нет {token}")
    command = str(cache["command"])
    if command.rsplit(" ", 1)[-1] not in cfg["cli"]["commands"]:
        errors.append(f"команда {command!r} не объявлена в cli.commands")
    cache_checks = list(cache.get("checks", []))
    if len(cache_checks) != len(set(cache_checks)):
        errors.append("bootstrap.ari_data.cache.checks содержит повторяющиеся имена")
    unknown_cache_checks = set(cache_checks) - set(cfg["checks"])
    if unknown_cache_checks:
        errors.append("bootstrap.ari_data.cache.checks содержит незарегистрированные "
                      f"имена: {sorted(unknown_cache_checks)}")

    repeat_columns = set(cfg["tables"]["ari_repeats"]["columns"])
    required_columns = {"partition_id", "ari_family", "n_compared", "na_reason",
                        "seed_a", "seed_b", "ari"}
    if not required_columns <= repeat_columns:
        errors.append("tables.ari_repeats не содержит обязательные ключи/диагностику: "
                      f"{sorted(required_columns - repeat_columns)}")
    if cfg["tables"]["ari_repeats"].get("ari_family_values") != ["seed", "data"]:
        errors.append("tables.ari_repeats.ari_family_values обязан быть ['seed', 'data']")
    if cfg["tables"]["ari_repeats"].get("repeat_index") != \
            "0-based внутри каждого ari_family и partition_id":
        errors.append("tables.ari_repeats.repeat_index должен явно фиксировать 0-based")
    metric_spec = cfg["metrics"]["level1"]
    if metric_spec["representative_scope"].get("owner") != "S7":
        errors.append("представитель-зависимая структурная диагностика обязана принадлежать S7")
    if metric_spec["representative_scope"].get("space") != \
            "centered_cross_sectional_pct_rank":
        errors.append("корреляции выходных фич обязаны считаться в pct-rank пространстве")
    partition_columns = set(cfg["tables"]["partition_metrics"]["columns"])
    for column in ("ari_data_n_valid", "ari_data_n_total"):
        if column not in partition_columns:
            errors.append(f"tables.partition_metrics: нет {column}")

    for name in cfg["axes"]["algorithm"]:
        method = cfg["methods"].get(name)
        if method is None or method["deterministic"]:
            continue
        if list(method["seeds"]) != list(seeds):
            errors.append(f"methods.{name}.seeds расходится с bootstrap.ari_seed.seeds: "
                          f"мультистарт на репликах обязан повторять протокол полного FIT")
    return errors


def _s7_contract_errors(cfg: dict[str, Any]) -> list[str]:
    """RankIC-first S7 must remain independent of the deferred B2 stage."""
    errors: list[str] = []
    scope = cfg["execution_scope"]
    if scope.get("mode") != "rankic_first":
        errors.append("execution_scope.mode must be rankic_first in S7")
    states = scope.get("cell_states", [])
    if "rankic_complete" not in states or "complete" not in states:
        errors.append("S7 cell states must distinguish rankic_complete from complete")
    if cfg["book"].get("status") != "deferred" or cfg["book"].get("stage") != "S8":
        errors.append("B2 must remain a deferred S8 downstream stage")
    if cfg["composite"].get("structure_window") != "FIT_only":
        errors.append("S7 output-feature structural metrics must use FIT only")
    grid_shape = cfg["composite"].get("score_grid", {})
    if grid_shape.get("rows") != cfg["windows"]["val"]["expected_rankic_bars"]:
        errors.append("composite.score_grid.rows must equal expected RankIC bars")
    reference = cfg["reference_controls"].get("exp33_icir_k30", {})
    if reference.get("atom_id") != "equal_rank__icir_K30":
        errors.append("the second S7 parity anchor must be equal_rank__icir_K30")
    if reference.get("control_id") != "exp33_icir_K30":
        errors.append("the second S7 parity control id must be exp33_icir_K30")
    if "rankic_metrics" not in cfg["tables"]:
        errors.append("S7 requires a separate rankic_metrics table")
    else:
        columns = set(cfg["tables"]["rankic_metrics"]["columns"])
        required = {"config_id", "mean_rankic", "n_bars_rankic", "state", "status",
                    "na_reason", "composite_score_sha256"}
        if not required <= columns:
            errors.append(f"rankic_metrics misses {sorted(required - columns)}")
        b2_fields = {"net_pnl", "sharpe", "calmar", "n_bars_book", "book_daily_path"}
        if columns & b2_fields:
            errors.append("rankic_metrics must not contain deferred B2 fields")
    return errors


def semantic_errors(cfg: dict[str, Any]) -> list[str]:
    """Инварианты, которые схема выразить не может (§3.1, §2.3, §5, §7.3)."""
    errors: list[str] = []
    axes = cfg["axes"]
    algorithms, representatives, ks = axes["algorithm"], axes["representative"], axes["k"]

    execution = cfg.get("execution_scope", {})
    enabled = list(execution.get("enabled_main_algorithms", []))
    deferred = list(execution.get("deferred_main_algorithms", []))
    if set(enabled) & set(deferred) or set(enabled) | set(deferred) != set(algorithms):
        errors.append("execution_scope должен без пересечений покрывать все main algorithms")
    if execution.get("discovery_enabled") is not False:
        errors.append("текущий ограниченный контур обязан оставлять discovery выключенным")

    n_cells = len(algorithms) * len(representatives) * len(ks)
    if n_cells != axes["expected_main_cells"]:
        errors.append(f"основных клеток {n_cells}, ожидалось {axes['expected_main_cells']}")
    n_parts = len(algorithms) * len(ks)
    if n_parts != axes["expected_partitions"]:
        errors.append(f"разбиений {n_parts}, ожидалось {axes['expected_partitions']}")
    if ks != sorted(ks, reverse=True):
        errors.append(f"уровни K должны идти по убыванию: {ks}")
    if any(k >= axes["k_identity"] for k in ks):
        errors.append(f"каждый K обязан быть меньше identity-уровня "
                      f"K={axes['k_identity']}: {ks}")
    if axes["k_identity"] >= axes["k_base"]:
        errors.append(f"identity-уровень {axes['k_identity']} обязан быть меньше "
                      f"base {axes['k_base']}")

    # дизайн B: вход кластеризации — strong, base остаётся внешним benchmark
    controls = cfg["controls"]
    if axes["clustering_universe"] != "strong":
        errors.append(f"вход кластеризации обязан быть strong, сейчас "
                      f"{axes['clustering_universe']!r}")
    if controls["base_k347"]["is_clustering_input"]:
        errors.append("base=347 не может быть входом кластеризации (дизайн B)")
    if controls["base_k347"]["n"] != axes["k_base"]:
        errors.append(f"controls.base_k347.n={controls['base_k347']['n']} расходится с "
                      f"axes.k_base={axes['k_base']}")
    identity = controls["strong_k263_identity"]
    if identity["k"] != axes["k_identity"] or identity["n"] != axes["k_identity"]:
        errors.append(f"identity-контроль обязан стоять на K={axes['k_identity']} "
                      f"и {axes['k_identity']} точках: k={identity['k']}, n={identity['n']}")
    if identity["in_factorial_grid"] or identity["n_runs"] != 1:
        errors.append("identity-контроль strong_K263 считается один раз и в решётку не входит")
    if cfg["similarity"]["n_points"] != axes["k_identity"]:
        errors.append(f"similarity.n_points={cfg['similarity']['n_points']} обязан равняться "
                      f"размеру strong {axes['k_identity']}")
    for key in ("corr", "distance", "kernel"):
        shape = cfg["similarity"][key].get("shape")
        if shape != [axes["k_identity"], axes["k_identity"]]:
            errors.append(f"similarity.{key}.shape={shape}, ожидалось "
                          f"[{axes['k_identity']}, {axes['k_identity']}]")
    if cfg["similarity"]["control_corr_base"]["is_clustering_input"]:
        errors.append("контрольная матрица по base не может быть входом кластеризации")
    if cfg["embedding"]["n_points"] != axes["k_identity"]:
        errors.append(f"embedding.n_points={cfg['embedding']['n_points']} обязан равняться "
                      f"размеру strong {axes['k_identity']}")
    if cfg["inputs"]["expected_n_strong"] != axes["k_identity"]:
        errors.append("inputs.expected_n_strong расходится с axes.k_identity")
    if cfg["inputs"]["expected_n_factors"] != axes["k_base"]:
        errors.append("inputs.expected_n_factors расходится с axes.k_base")

    null = controls["external_null"]
    if sorted(null["k_with_external_null"]) != sorted(ks):
        errors.append(f"внешний нуль объявлен на {null['k_with_external_null']}, "
                      f"а решётка считается на {ks}")
    missing = set(null["k_without_external_null"])
    if missing != {axes["k_identity"]}:
        errors.append(f"без внешнего нуля обязан остаться только identity-уровень "
                      f"{axes['k_identity']}: {sorted(missing)}")
    if set(null["k_with_external_null"]) - set(null["exp33_k_levels"]):
        errors.append("внешний нуль обещан на K, которых нет среди K_LEVELS exp33")
    if not null["recompute_forbidden"]:
        errors.append("пересчёт random-наборов запрещён решением Q7")

    benchmark_ids = [item["id"] for item in controls["benchmarks"]["items"]]
    if benchmark_ids != ["base_K347_equal_rank", "strong_K263_equal_rank"]:
        errors.append(f"benchmark-ов должно быть ровно два и в фиксированном порядке: "
                      f"{benchmark_ids}")
    for item in controls["benchmarks"]["items"]:
        if dotted(cfg, item["reference"]) is _MISSING:
            errors.append(f"benchmark {item['id']}: нет ссылки {item['reference']}")

    errors.extend(_threshold_rule_errors(cfg))
    errors.extend(_check_band_errors(cfg))
    errors.extend(_tie_errors(cfg))
    errors.extend(_method_contract_errors(cfg))
    errors.extend(_ari_data_errors(cfg))
    errors.extend(_s7_contract_errors(cfg))

    # внутренние индексы определены только при 1 < K < n_points (§4)
    n_points = cfg["similarity"]["n_points"]
    applicability = cfg["metrics"]["level1"]["internal_indices_applicability"]
    outside = [k for k in ks if not 1 < k < n_points]
    if outside:
        errors.append(f"внутренние индексы не определены при K={outside}: правило "
                      f"{applicability['rule']}")
    if 1 < axes["k_identity"] < n_points:
        errors.append("identity-уровень обязан лежать вне области внутренних индексов: "
                      "при K = n все кластеры singleton")
    if "singleton" not in applicability["identity_control"]:
        errors.append("metrics.level1.internal_indices_applicability.identity_control обязан "
                      "называть причину: при K = n все кластеры singleton")

    for name in algorithms:
        method = cfg["methods"].get(name)
        if method is None:
            errors.append(f"methods.{name} отсутствует, хотя алгоритм есть в оси")
            continue
        seeds = method["seeds"]
        if method["deterministic"] and len(seeds) > 1:
            errors.append(f"methods.{name}: детерминированный метод с {len(seeds)} сидами")
        if not method["deterministic"] and len(seeds) < 2:
            errors.append(f"methods.{name}: недетерминированный метод без набора сидов")

    for name in representatives:
        if name not in cfg["representatives"]:
            errors.append(f"representatives.{name} отсутствует")
        if name not in cfg["composite"]["within_cluster_weight"]:
            errors.append(f"composite.within_cluster_weight.{name} отсутствует")

    disc = cfg["discovery"]
    total_params = 0
    for name in ("hdbscan", "affinity_propagation"):
        grid = disc[name]["grid"]
        size = 1
        for values in grid.values():
            size *= len(values)
        if size != disc[name]["expected_param_cells"]:
            errors.append(f"discovery.{name}: сетка даёт {size} клеток, "
                          f"объявлено {disc[name]['expected_param_cells']}")
        total_params += size
    if total_params != disc["expected_param_cells"]:
        errors.append(f"discovery: всего {total_params} клеток параметров, "
                      f"объявлено {disc['expected_param_cells']}")
    expected_rows = total_params * len(disc["representatives"])
    if expected_rows != disc["expected_metric_rows"]:
        errors.append(f"discovery: строк метрик {expected_rows}, "
                      f"объявлено {disc['expected_metric_rows']}")

    for key, value in cfg["inputs"].items():
        if isinstance(value, str) and ("/" in value) and not _is_local_relative(value):
            errors.append(f"inputs.{key}: путь обязан быть относительным без '..': {value}")
    for key, value in cfg["outputs"].items():
        if isinstance(value, str) and not _is_local_relative(value):
            errors.append(f"outputs.{key}: путь обязан быть относительным без '..': {value}")

    windows = cfg["windows"]
    if windows["fit"]["end"] >= windows["val"]["start"]:
        errors.append("окна FIT и VAL пересекаются по датам")
    if cfg["book"]["sim_window"] != [windows["val"]["start"], windows["val"]["end"]]:
        errors.append("book.sim_window не совпадает с окном VAL")
    if windows["forbidden"]["test_holdout_from"] <= windows["val"]["end"]:
        errors.append("граница test/holdout обязана лежать после конца VAL")

    for key, value in cfg["tolerances"].items():
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if key.endswith("_min"):
                continue
            if value <= 0:
                errors.append(f"tolerances.{key} обязан быть положительным: {value}")

    for var, value in cfg["environment"]["threads"].items():
        if value != "1":
            errors.append(f"environment.threads.{var} обязан быть '1', сейчас {value!r}")

    question_ids = {q["id"] for q in cfg["open_questions"]}
    if len(question_ids) != len(cfg["open_questions"]):
        errors.append("идентификаторы open_questions не уникальны")
    for key, meta in cfg["provenance"].items():
        if dotted(cfg, key) is _MISSING:
            errors.append(f"provenance.{key}: такого пути в конфигурации нет")
        if meta["source"] == "agent_default":
            question = meta.get("question")
            if question not in question_ids:
                errors.append(f"provenance.{key}: agent_default без открытого вопроса "
                              f"(question={question!r})")

    for table, spec in cfg["tables"].items():
        columns = spec["columns"]
        if len(columns) != len(set(columns)):
            errors.append(f"tables.{table}: колонки не уникальны")
    if "config_id" not in cfg["tables"]["method_metrics"]["columns"]:
        errors.append("tables.method_metrics: нет колонки config_id")
    if "mean_rankic" not in cfg["tables"]["method_metrics"]["columns"]:
        errors.append("tables.method_metrics: нет колонки mean_rankic")
    if "partition_id" not in cfg["tables"]["partition_metrics"]["columns"]:
        errors.append("tables.partition_metrics: нет колонки partition_id")
    if cfg["tables"]["method_metrics"].get("expected_rows") != axes["expected_main_cells"]:
        errors.append("tables.method_metrics.expected_rows не совпадает с числом клеток")
    if cfg["tables"]["discovery_metrics"].get("expected_rows") != disc["expected_metric_rows"]:
        errors.append("tables.discovery_metrics.expected_rows не совпадает с discovery")

    return errors


def validate_config(cfg: dict[str, Any] | None = None, *, path=None) -> list[str]:
    """Полная проверка конфигурации: схема плюс смысловые инварианты."""
    cfg = cfg if cfg is not None else load(path)
    return schema_errors(cfg, "config") + semantic_errors(cfg)


def validate_manifest(manifest: dict[str, Any]) -> list[str]:
    """Проверка паспорта прогона схемой run_manifest."""
    return schema_errors(manifest, "run_manifest")


def validate_geometry_manifest(manifest: dict[str, Any]) -> list[str]:
    """Проверить полный S2 geometry manifest отдельной схемой."""
    return schema_errors(manifest, "geometry_manifest")
