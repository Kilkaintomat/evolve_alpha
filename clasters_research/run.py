#!/usr/bin/env python
"""CLI исследования кластеризации факторов: план и подготовка общих кэшей.

Назначение: показать замороженный дизайн (оси, клетки, входы, пути, допуски) и
            подготовить dry-run пользовательской команды, ничего не вычисляя.
Входы:      clasters_research/config.json и схемы clasters_research/schemas/.
Выходы:     печать плана в текстовом или JSON виде; код возврата по §cli.exit_codes.
План:       clasters_research/AGENT_PLAN.md, §6 (команды) и §7.3 (сессия S1).

`list`, `status` и `--dry-run` не читают parquet, не импортируют numpy/pandas и (кроме
`status`, который вообще ничего не пишет) ничего не создают. Сессия S2 добавила
`preflight`, S6 — `prepare-ari-data`, S7 — read-only `parity-rankic`, а S9 — `run` и
`status`. Все вычислительные команды запускает только пользователь (§2.11). `report`
появится в S11 и пока выходит с кодом 2; `discover` заблокирован, пока открыт Q16.

Запуск (команды выполняет пользователь):
    source clasters_research/env.sh
    clasters_research/.runtime/venv/bin/python clasters_research/run.py list
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from clasters import config as config_mod  # noqa: E402
from clasters import formats, grid, manifest, paths  # noqa: E402

EXIT_OK = 0
EXIT_NOT_IMPLEMENTED = 2
EXIT_INVALID_CONFIG = 3
EXIT_PATH_GUARD = 4
EXIT_PREFLIGHT_BLOCKED = 5

NOT_IMPLEMENTED = {
    "report": "S11 (агрегация и отчёт)",
}


# ---------------------------------------------------------------------------
# сборка описания плана
# ---------------------------------------------------------------------------

def input_state(cfg: dict) -> list[dict]:
    """Состояние входных файлов: путь, вид, наличие. Содержимое не читается."""
    keys = ("wides_dir", "wides_checksums", "factor_stats", "reliability", "set_structure",
            "exp33_arms", "exp33_feature_sets", "exp33_random_null", "exp33_icir_grid",
            "exp33_control_dir", "library_dir", "library_run_meta", "archive_signs",
            "strong_universe_dir", "strong_universe_report", "panel_dir")
    rows = []
    for key in keys:
        value = cfg["inputs"].get(key)
        if not isinstance(value, str):
            continue
        path = paths.REPO_ROOT / value
        row = {"key": key, "path": value, "exists": path.exists(),
               "kind": "dir" if path.is_dir() else "file"}
        if path.is_dir():
            try:
                row["n_parquet"] = sum(1 for _ in path.glob("*.parquet"))
                row["n_entries"] = sum(1 for _ in path.iterdir())
            except OSError:
                row["n_parquet"] = None
                row["n_entries"] = None
        rows.append(row)
    return rows


def plan_payload(cfg: dict, *, algorithm: str | None, k: int | None,
                 representative: str | None) -> dict:
    """Машиночитаемое описание плана для `list --json` и dry-run."""
    cells = grid.filter_cells(grid.main_cells(cfg), algorithm=algorithm, k=k,
                              representative=representative)
    discovery = grid.discovery_params(cfg)
    if algorithm in grid.DISCOVERY_ALGORITHMS:
        discovery = grid.discovery_params(cfg, algorithm)
    return {
        "research_id": cfg["research_id"],
        "plan": cfg["plan"],
        "config": {"path": paths.rel(paths.CONFIG), "sha256": config_mod.sha256(),
                   "schema_version": cfg["schema_version"], "frozen_at": cfg.get("frozen_at")},
        "axes": cfg["axes"],
        "execution_scope": cfg["execution_scope"],
        "controls": cfg["controls"],
        "control_rows": grid.control_rows(cfg),
        "selection": {"algorithm": algorithm, "k": k, "representative": representative,
                      "n_cells": len(cells)},
        "cells": [cell["config_id"] for cell in cells],
        "partitions": [p["partition_id"] for p in grid.partitions(cfg)],
        "discovery": {"params": [d["discovery_id"] for d in discovery],
                      "expected_metric_rows": cfg["discovery"]["expected_metric_rows"]},
        "windows": cfg["windows"],
        "book": cfg["book"],
        "bootstrap": cfg["bootstrap"],
        "tolerances": cfg["tolerances"],
        "checks": cfg["checks"],
        "thresholds_effective": {
            "n_points": cfg["embedding"]["n_points"],
            "eps_float64": config_mod.EPS_FLOAT64,
            "eigen_rel_tol": config_mod.eigen_rel_tol(cfg["embedding"]["n_points"]),
            "negative_mass_bound": config_mod.negative_mass_bound(cfg["embedding"]["n_points"]),
        },
        "reference_controls": cfg["reference_controls"],
        "inputs": input_state(cfg),
        "outputs": paths.path_map(),
        "tables": {name: formats.table_path(cfg, name) for name in formats.TABLES},
        "environment": manifest.environment_block(heavy=False),
        "open_questions": cfg["open_questions"],
        "agent_defaults": sorted(key for key, meta in cfg["provenance"].items()
                                 if meta["source"] == "agent_default"),
    }


# ---------------------------------------------------------------------------
# печать
# ---------------------------------------------------------------------------

def _line(title: str) -> None:
    print(f"\n== {title} " + "=" * max(0, 74 - len(title)))


def _band(spec: dict) -> str:
    """Короткое человекочитаемое представление полосы проверки."""
    for key in ("value_at_frozen_n", "value", "rule"):
        if key in spec:
            value = spec[key]
            return f"{value:.6g}" if isinstance(value, float) else str(value)
    return ", ".join(f"{k}={v}" for k, v in spec.items() if k not in ("why", "source", "question"))


def print_plan(cfg: dict, payload: dict, *, show_cells: bool) -> None:
    """Человекочитаемый план: оси, клетки, входы, пути, замороженные числа."""
    print(f"{cfg['title']} [{cfg['research_id']}]")
    print(f"план:    {cfg['plan']}")
    print(f"config:  {payload['config']['path']}  sha256 {payload['config']['sha256'][:16]}  "
          f"схема {payload['config']['schema_version']}  заморожен {payload['config']['frozen_at']}")

    _line("оси и клетки")
    axes = cfg["axes"]
    print(f"алгоритмы     ({len(axes['algorithm'])}): {', '.join(axes['algorithm'])}")
    print(f"представители ({len(axes['representative'])}): {', '.join(axes['representative'])}")
    print(f"K             ({len(axes['k'])}): {', '.join(str(k) for k in axes['k'])}")
    print(f"основных клеток: {axes['expected_main_cells']}, разбиений: "
          f"{axes['expected_partitions']}, exact-K обязателен: {axes['exact_k_required']}")
    scope = payload["execution_scope"]
    print(f"активный контур: {', '.join(scope['enabled_main_algorithms'])}; "
          f"отложено: {', '.join(scope['deferred_main_algorithms'])}; "
          f"discovery: {'включён' if scope['discovery_enabled'] else 'отложен'}")
    sel = payload["selection"]
    print(f"выбрано фильтром: {sel['n_cells']} клеток "
          f"(algorithm={sel['algorithm']}, k={sel['k']}, representative={sel['representative']})")
    if show_cells:
        for config_id in payload["cells"]:
            print(f"  {config_id}")

    _line("discovery без фиксированного K")
    for name in grid.DISCOVERY_ALGORITHMS:
        spec = cfg["discovery"][name]
        print(f"{name}: {spec['expected_param_cells']} клеток параметров, {spec['impl']}")
        for key, values in spec["grid"].items():
            print(f"    {key}: {values}")
    print(f"строк discovery-метрик: {cfg['discovery']['expected_metric_rows']} "
          f"(клетки x {len(cfg['discovery']['representatives'])} представителя)")

    _line("окна и книга")
    fit, val = cfg["windows"]["fit"], cfg["windows"]["val"]
    print(f"FIT {fit['start']}..{fit['end']}  ожидаемых баров {fit['expected_bars']} "
          f"(хвост -{fit['tail_trim_bars']})")
    print(f"VAL {val['start']}..{val['end']}  книга {val['expected_book_bars']} баров, "
          f"RankIC {val['expected_rankic_bars']} баров")
    print(f"test/holdout с {cfg['windows']['forbidden']['test_holdout_from']} не читается: "
          f"{'; '.join(cfg['windows']['forbidden']['enforced_by'])}")
    book = cfg["book"]
    print(f"книга {book['name']}: top_k={book['top_k']}, n_drop={book['n_drop']}, "
          f"fee={book['fee_per_side']}, beta_window={book['beta_window_bars']}, "
          f"окно {book['sim_window'][0]}..{book['sim_window'][1]}")
    print(f"критерий победителя: {cfg['metrics']['level2']['winner_rule']} "
          f"(переопределение запрещено: {not cfg['metrics']['level2']['winner_override_allowed']})")

    _line("сиды и допуски")
    for name in cfg["axes"]["algorithm"]:
        method = cfg["methods"][name]
        seeds = method["seeds"]
        seed_text = "детерминированный" if method["deterministic"] else f"{len(seeds)} сидов"
        print(f"{name:9s} {method['family']:14s} вход={method.get('input', '-'):6s} "
              f"{seed_text}, канон: {method['canonical_rule']}")
    boot = cfg["bootstrap"]
    print(f"bootstrap RankIC: block={boot['rankic_ci']['block_bars']}, "
          f"n={boot['rankic_ci']['n_boot']}, seed={boot['rankic_ci']['seed']}")
    print(f"bootstrap ARI:    block={boot['ari_data']['block_bars']}, "
          f"повторов={boot['ari_data']['n_repeat']}, seed={boot['ari_data']['seed']}")
    for key, value in cfg["tolerances"].items():
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            print(f"  {key} = {value:g}")

    _line("входные файлы (только чтение)")
    for row in payload["inputs"]:
        mark = "есть" if row["exists"] else "НЕТ"
        extra = ""
        if row.get("n_parquet") is not None:
            extra = f"  parquet={row['n_parquet']} всего={row['n_entries']}"
        print(f"  [{mark:4s}] {row['key']:20s} {row['path']}{extra}")

    _line("наборы и контроли (дизайн B)")
    axes = cfg["axes"]
    ladder = cfg["controls"]["set_ladder"]
    print(f"вход кластеризации: {axes['clustering_universe']} = {axes['k_identity']} факторов; "
          f"base = {axes['k_base']} только как внешний benchmark")
    print(f"вложенность обязательна для: {', '.join(ladder['nesting_required_for'])}")
    print(f"identity-контроль: strong_K{axes['k_identity']}, один прогон, вне решётки")
    print(f"сравнение алгоритмов: K = {', '.join(str(k) for k in axes['k'])} "
          f"({axes['expected_main_cells']} клеток, {axes['expected_partitions']} разбиений)")
    null = cfg["controls"]["external_null"]
    print(f"внешний нуль random_K: есть на {null['k_with_external_null']}, "
          f"нет на {null['k_without_external_null']} -> "
          f"{null['missing_value']} ({null['missing_reason']})")

    _line("границы проверок PASS / WARN / BLOCKED")
    eff = payload["thresholds_effective"]
    print(f"n={eff['n_points']}, eps={eff['eps_float64']:.17g} -> "
          f"порог eigenvalue n*eps={eff['eigen_rel_tol']:.6g}, "
          f"граница отрицательной массы n^2*eps={eff['negative_mass_bound']:.6g}")
    for name, spec in cfg["checks"].items():
        if not isinstance(spec, dict) or "pass" not in spec:
            continue
        low = _band(spec["pass"])
        warn = spec.get("warn")
        high = "нет полосы" if warn is None else _band(warn)
        blocked = "никогда" if spec.get("blocked") is None else "выше WARN"
        print(f"  {name:26s} PASS<={low!s:24s} WARN<={high!s:24s} BLOCKED: {blocked}")
    level2 = cfg["metrics"]["level2"]
    print(f"дубликат композита: max|score_A-score_B| <= "
          f"{level2['composite_duplicate']['tol']:g} ({level2['composite_duplicate']['field']})")
    print(f"совпадение метрики: |dmean_rankic| <= {level2['metric_tie']['tol']:g} "
          f"({level2['metric_tie']['field']}); "
          f"статистическая ничья — {level2['statistical_tie']['decision']}")

    _line("контроли exp33")
    struct = cfg["reference_controls"]["full_k347_structure"]
    print(f"full_K347: mean|corr|={struct['mean_abs_corr']:.6f}, "
          f"p90={struct['p90_abs_corr']:.6f}, effective_rank={struct['effective_rank']:.6f} "
          f"(гейт {struct['gate']}, допуск {cfg['tolerances']['struct_control_rel_tol']:g})")
    eq = cfg["reference_controls"]["equal_rank_full_k347"]
    print(f"equal_rank full_K347: mean_rankic={eq['mean_rankic']:.6f}, "
          f"net_pnl={eq['net_pnl']:.6f}, баров {eq['n_bars_rankic']}/{eq['n_bars_book']}")
    strong = cfg["reference_controls"]["equal_rank_strong_k263"]
    print(f"equal_rank strong_K263: эталона нет ({strong['gate']}), считается нами; "
          f"числовой PNL-эталон открыт (Q8)")
    atom = cfg["reference_controls"]["exp33_icir_k30"]
    print(f"второй parity-якорь: {atom['control_id']} -> {atom['atom_id']} "
          f"(mean_rankic={atom['mean_rankic']:.6f}, {atom['gate']})")
    print("benchmark: " + " + ".join(item["id"] for item in cfg["controls"]["benchmarks"]["items"])
          + " — показываются оба, выбор по PNL запрещён")

    _line("пути вывода (всё внутри clasters_research/)")
    for key, value in payload["outputs"].items():
        print(f"  {key:14s} {value}")

    _line("окружение процесса")
    env = payload["environment"]
    print(f"python {env['python_version']} [{env['python_executable']}]")
    print(f"{env['platform']} / {env['machine']}")
    print("потоки: " + ", ".join(f"{k}={v}" for k, v in env["thread_env"].items()))
    print("служебные каталоги: " + ", ".join(f"{k}={v}" for k, v in env["runtime_dirs"].items()))
    print("данные: " + ", ".join(f"{k}={v}" for k, v in env["alpha_env"].items()))
    versions = ", ".join(f"{k}={v}" for k, v in env["library_versions"].items() if v)
    missing = ", ".join(k for k, v in env["library_versions"].items() if not v)
    print(f"версии: {versions}")
    print(f"не установлены: {missing or '-'}")
    print(f"git: {env['git']['branch']} {str(env['git']['commit'])[:12]} "
          f"dirty={env['git']['dirty']}")

    _line("открытые вопросы (решает пользователь)")
    for question in cfg["open_questions"]:
        print(f"  {question['id']}: {question['topic']} -> по умолчанию {question['default']} "
              f"(нужно до {question['blocking_before']})")
    print(f"значений с source=agent_default: {len(payload['agent_defaults'])} "
          f"(см. clasters_research/OPEN_QUESTIONS.md)")


def print_validation(errors: list[str], *, schema_checked: bool) -> None:
    """Итог проверки конфигурации и сетки."""
    _line("проверка config.json")
    print(f"схема: {'проверена' if schema_checked else 'НЕ проверена (нет jsonschema)'}")
    if errors:
        print(f"ОШИБКИ ({len(errors)}):")
        for err in errors:
            print(f"  - {err}")
    else:
        print("инварианты: PASS (90 клеток, вход strong, локальные пути, provenance на месте)")


# ---------------------------------------------------------------------------
# команды
# ---------------------------------------------------------------------------

def cmd_list(args: argparse.Namespace) -> int:
    """`list` — печать плана и состояния. Ничего не считает и не пишет."""
    cfg = config_mod.load()
    errors = config_mod.validate_config(cfg) + grid.check_grid(cfg)
    payload = plan_payload(cfg, algorithm=args.algorithm, k=args.k,
                           representative=args.representative)
    if args.json:
        payload["validation"] = {"errors": errors,
                                 "schema_checked": config_mod.jsonschema_available()}
        print(json.dumps(payload, ensure_ascii=False, indent=1, default=str))
    else:
        print_plan(cfg, payload, show_cells=args.cells)
        print_validation(errors, schema_checked=config_mod.jsonschema_available())
    return EXIT_INVALID_CONFIG if errors else EXIT_OK


def cmd_dry_run(args: argparse.Namespace, mode: str) -> int:
    """Показать, что накрыла бы команда пользователя, не выполняя её."""
    cfg = config_mod.load()
    errors = config_mod.validate_config(cfg) + grid.check_grid(cfg)
    if errors:
        print_validation(errors, schema_checked=config_mod.jsonschema_available())
        return EXIT_INVALID_CONFIG

    planned = manifest.planned_cell_ids(cfg, algorithm=args.algorithm, mode=mode,
                                        k=getattr(args, "k", None),
                                        representative=getattr(args, "representative", None))
    run_id = manifest.new_run_id(config_mod.sha8())
    skeleton = manifest.skeleton(cfg, run_id=run_id, algorithm=args.algorithm, mode="dry_run",
                                 planned_cells=planned)
    manifest_errors = config_mod.validate_manifest(skeleton)

    print(f"dry-run {mode} --algorithm {args.algorithm}"
          f"{f' --k {args.k}' if getattr(args, 'k', None) else ''}"
          f"{f' --representative {args.representative}' if getattr(args, 'representative', None) else ''}")
    print(f"клеток к расчёту: {len(planned)}")
    for cell_id in planned:
        print(f"  {cell_id}")
    print(f"run_id заготовки: {run_id}")
    print(f"каталог вывода:   {skeleton['outputs']['run_dir']} (не создан: dry-run не пишет)")
    print(f"файлы прогона:    {', '.join(cfg['outputs']['run_files'])}")
    print(f"паспорт прогона:  stage=skeleton, схема "
          f"{'PASS' if not manifest_errors else 'ОШИБКИ'}")
    for err in manifest_errors:
        print(f"  - {err}")
    print("\nничего не посчитано и не записано: вычисления запускает только пользователь "
          "(§2.11); чтобы посчитать эти клетки, повтори команду без --dry-run")
    return EXIT_INVALID_CONFIG if manifest_errors else EXIT_OK


def cmd_not_implemented(args: argparse.Namespace, command: str) -> int:
    """Честный отказ: вычислительный слой этой команды ещё не написан."""
    print(f"команда `{command}` появится в сессии {NOT_IMPLEMENTED[command]}.")
    print("агент вычисления не запускает; после реализации команду выполняет пользователь "
          "(AGENT_PLAN.md §2.11).")
    return EXIT_NOT_IMPLEMENTED


def cmd_run(args: argparse.Namespace) -> int:
    """S9: посчитать выбранные клетки одного алгоритма (только пользователь)."""
    from clasters import orchestrator  # noqa: PLC0415
    from clasters import run_store  # noqa: PLC0415

    cfg = config_mod.load()
    try:
        orchestrator.resolve_scope(cfg, args.algorithm)
    except orchestrator.ScopeError as exc:
        print(f"run BLOCKED: {exc}", file=sys.stderr)
        return EXIT_PREFLIGHT_BLOCKED

    if args.dry_run:
        return cmd_dry_run(args, "run")

    try:
        outcome = orchestrator.run_algorithm(
            cfg, algorithm=args.algorithm, k=args.k,
            representative=args.representative, force=bool(args.force),
            progress=lambda message: print(message, flush=True),
        )
    except (orchestrator.OrchestratorError, run_store.RunStoreError,
            OSError, ValueError, KeyError) as exc:
        print(f"run BLOCKED: {exc}", file=sys.stderr)
        return EXIT_PREFLIGHT_BLOCKED

    print(f"\nrun: {outcome.status}  run_id={outcome.run_id} "
          f"({'resume' if outcome.resumed else 'new'})")
    if outcome.reason:
        print(f"причина: {outcome.reason}")
    print(f"каталог: {outcome.run_dir}")
    print(f"клетки:  planned={len(outcome.planned)} "
          f"rankic_complete={len(outcome.rankic_complete)} "
          f"blocked={len(outcome.blocked)} pending={len(outcome.pending)}")
    print(f"атомы:   разбиений посчитано={len(outcome.computed_partitions)} "
          f"переиспользовано={len(outcome.reused_partitions)}; "
          f"клеток посчитано={len(outcome.computed_cells)} "
          f"переиспользовано={len(outcome.reused_cells)}")
    for item in outcome.checks:
        print(f"  [{str(item['status']):7s}] {item['name']}: "
              f"{item.get('partition_id', '')} {item.get('observed')}")
    for path in sorted(outcome.files.values()):
        print(f"  файл: {path}")
    return EXIT_OK if outcome.status in ("PASS", "WARN") else EXIT_PREFLIGHT_BLOCKED


def cmd_discover(args: argparse.Namespace) -> int:
    """S9: discovery-трек остаётся выключенным, пока пользователь не закроет Q16."""
    from clasters import orchestrator  # noqa: PLC0415

    cfg = config_mod.load()
    if args.dry_run:
        # предпросмотр ничего не пишет и не считает, но обязан назвать блокировку
        code = cmd_dry_run(args, "discover")
        print("\nвнимание: discovery_disabled — реальный запуск этой сетки запрещён "
              "(config.execution_scope.discovery_enabled=false, Q16 открыт)")
        return code
    try:
        orchestrator.check_discovery_enabled(cfg)
    except orchestrator.ScopeError as exc:
        print(f"discover BLOCKED: {exc}", file=sys.stderr)
        return EXIT_PREFLIGHT_BLOCKED
    print("discover BLOCKED: контур discovery не реализован в rankic-first прогоне",
          file=sys.stderr)
    return EXIT_PREFLIGHT_BLOCKED


def cmd_status(args: argparse.Namespace) -> int:
    """S9: состояние прогонов по манифестам и метаданным атомов; parquet не читается."""
    from clasters import run_store  # noqa: PLC0415

    cfg = config_mod.load()
    report = run_store.status_report(cfg, algorithm=args.algorithm, run_id=args.run_id)
    _line("прогоны")
    print(f"алгоритмы: {', '.join(report['algorithms'])}")
    if not report["runs"]:
        print("прогонов нет: ни один run ещё не создавал artifacts/runs/")
        return EXIT_OK
    for run in report["runs"]:
        counts = run["counts"]
        print(f"\n{run['run_id']}  {run['algorithm']}  stage={run['stage']} "
              f"status={run['run_status']}")
        print(f"  каталог: {run['run_dir']}")
        print(f"  клетки:  planned={counts['planned']} "
              f"rankic_complete={counts['rankic_complete']} "
              f"blocked={counts['blocked']} pending={counts['pending']}")
        print(f"  разбиения готовы: {', '.join(run['partitions_ready']) or '—'}")
        if run["lock"] is not None:
            stale = {True: "устарел", False: "живой", None: "неизвестно"}[run["lock"]["stale"]]
            print(f"  lock:    pid={run['lock']['pid']} host={run['lock']['host']} "
                  f"с {run['lock']['started_utc']} ({stale}; автоматически не снимается)")
        if run["last_error"]:
            print(f"  ошибка:  {run['last_error']}")
        for config_id, cell in sorted(run["cells"].items()):
            if cell["state"] != run_store.RANKIC_COMPLETE:
                print(f"    {config_id:34s} {cell['state']:16s} "
                      f"{cell['na_reason'] or cell['reason']}")
    return EXIT_OK


def cmd_preflight(args: argparse.Namespace) -> int:
    """User-only S2 computation; imports heavy modules only after explicit dispatch."""
    from clasters import data as data_mod  # noqa: PLC0415
    from clasters import geometry as geometry_mod  # noqa: PLC0415
    from clasters import s2  # noqa: PLC0415

    cfg = config_mod.load()
    try:
        result = s2.run_preflight(
            cfg,
            force_rebuild=bool(args.force_rebuild),
            verify_wide_files=not bool(args.skip_wide_hashes),
            progress=lambda message: print(message, flush=True),
        )
    except (data_mod.DataContractError, geometry_mod.GeometryError, OSError, ValueError) as exc:
        print(f"preflight BLOCKED: {exc}", file=sys.stderr)
        return EXIT_PREFLIGHT_BLOCKED

    manifest = result.manifest
    print(f"preflight: {result.status}  cache={'reused' if result.from_cache else 'built'}")
    print(f"manifest:  {paths.rel(result.cache_files.manifest)}")
    print(f"checks:    {paths.rel(result.cache_files.checks)}")
    print(f"arrays:    {paths.rel(result.cache_files.arrays)}")
    inputs = manifest["inputs"]
    windows = manifest["windows"]
    geo = manifest["geometry"]
    print(f"factors:   base={inputs['n_base_factors']} strong={inputs['n_strong_factors']}")
    print(f"fingerprint: library={inputs['library_fingerprint']} "
          f"strong={inputs['strong_fids_sha256']}")
    print(f"FIT:       {windows['fit']['start']}..{windows['fit']['end']} "
          f"bars={windows['fit']['n_bars']} sha256={windows['fit']['dates_sha256']}")
    print(f"geometry:  corr={manifest['arrays']['corr_shape']} E={manifest['arrays']['embedding_shape']} "
          f"negative_mass={geo['embedding_negative_mass_fraction']:.6g}")
    print(f"spectrum:  n={geo['spectrum_length']} kept={geo['embedding_dim']} "
          f"lambda_max={geo['spectrum_max']:.6g} lambda_min={geo['spectrum_min']:.6g} "
          f"threshold={geo['embedding_eigen_abs_tol']:.6g}")
    print(f"exp33:     max relative delta={geo['base_structure_max_relative_delta']:.6g}")
    for item in manifest["checks"]:
        print(f"  [{item['status']:7s}] {item['name']}: {item['observed']}")
    return EXIT_PREFLIGHT_BLOCKED if result.status == "BLOCKED" else EXIT_OK


def cmd_prepare_ari_data(args: argparse.Namespace) -> int:
    """User-only S6 computation of the shared moving-block FIT geometry."""
    from clasters import data as data_mod  # noqa: PLC0415
    from clasters import s6_ari_cache  # noqa: PLC0415

    cfg = config_mod.load()
    try:
        result = s6_ari_cache.run_prepare(
            cfg,
            force_rebuild=bool(args.force_rebuild),
            progress=lambda message: print(message, flush=True),
        )
    except (data_mod.DataContractError, s6_ari_cache.AriDataCacheError,
            OSError, ValueError) as exc:
        print(f"prepare-ari-data BLOCKED: {exc}", file=sys.stderr)
        return EXIT_PREFLIGHT_BLOCKED

    print(f"prepare-ari-data: {result.status}  "
          f"cache={'reused' if result.from_cache else 'built'}")
    print(f"manifest: {paths.rel(result.files.manifest)}")
    print(f"arrays:   {paths.rel(result.files.arrays)}")
    for item in result.manifest["checks"]:
        print(f"  [{item['status']:7s}] {item['name']}: {item['observed']}")
    return EXIT_PREFLIGHT_BLOCKED if result.status == "BLOCKED" else EXIT_OK


def _identity_membership(fids, factor_stats):
    """Minimal singleton membership used only by the equal-rank parity controls."""
    import pandas as pd  # noqa: PLC0415

    stats = factor_stats.set_index("fid")
    rows = []
    for cluster_id, fid in enumerate(sorted(map(str, fids))):
        rows.append({
            "cluster_id": cluster_id, "cluster_size": 1, "fid": fid,
            "sign_fit": float(stats.at[fid, "sign_fit"]),
            "is_medoid": True, "is_best_fit": True,
        })
    return pd.DataFrame(rows)


def cmd_parity_rankic(args: argparse.Namespace) -> int:
    """User-only, read-only S7 parity against one published exp33 atom."""
    import numpy as np  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415

    from clasters import data as data_mod  # noqa: PLC0415
    from clasters import s7_composite, s7_context, s7_rankic  # noqa: PLC0415

    cfg = config_mod.load()
    control = str(args.control)
    feature_sets = json.loads(paths.repo_input(
        cfg["inputs"]["exp33_feature_sets"]
    ).read_text(encoding="utf-8"))
    if control == "base_K347_equal_rank":
        ref = cfg["reference_controls"]["equal_rank_full_k347"]
        fids = tuple(feature_sets["fids_sorted"])
        atom_id = str(ref["column"])
    elif control == "exp33_icir_K30":
        ref = cfg["reference_controls"]["exp33_icir_k30"]
        matches = [row for row in feature_sets["sets"] if row.get("set_id") == "icir_K30"]
        if len(matches) != 1:
            print("parity-rankic BLOCKED: feature set icir_K30 is not unique", file=sys.stderr)
            return EXIT_PREFLIGHT_BLOCKED
        fids = tuple(matches[0]["fids"])
        atom_id = str(ref["atom_id"])
    else:  # diagnostic identity control has no published external reference
        fids = None
        ref = None
        atom_id = "strong_K263_equal_rank"

    try:
        context = s7_context.prepare_s7_context(
            cfg, fids=fids, progress=lambda message: print(message, flush=True),
        )
        selected = context.universe.strong_fids if fids is None else tuple(sorted(fids))
        membership = _identity_membership(selected, context.factor_stats)
        scores = {
            representative: s7_composite.build_composite(
                context.centered_ranks, membership, representative,
                dates=context.windows.val_rankic_dates,
                secids=context.windows.columns,
            )
            for representative in cfg["axes"]["representative"]
        }
        ours = scores["medoid"]
        daily = s7_rankic.daily_rankic(
            ours, context.target, context.windows.val_rankic_dates,
            config_id=atom_id,
        )["rankic"]
        expected = int(cfg["windows"]["val"]["expected_rankic_bars"])
        if len(daily) != expected or not np.isfinite(daily.to_numpy()).all():
            print(f"parity-rankic BLOCKED / insufficient_bars: "
                  f"{int(np.isfinite(daily).sum())}/{len(daily)}", file=sys.stderr)
            return EXIT_PREFLIGHT_BLOCKED

        if control == "strong_K263_equal_rank":
            deltas = [s7_rankic.score_max_abs_delta(ours, score)
                      for score in scores.values()]
            maximum = max(deltas)
            print(f"control: {control} (diagnostic, no published reference)")
            print(f"three-representative max|score delta|: {maximum:.17g}")
            print(f"n_bars_rankic: {len(daily)}; mean_rankic: {float(daily.mean()):.17g}")
            print("status: PASS" if maximum <= 1e-12 else "status: BLOCKED")
            return EXIT_OK if maximum <= 1e-12 else EXIT_PREFLIGHT_BLOCKED

        reference_score = pd.read_parquet(paths.repo_input(ref["scores"]))
        reference_score.index = pd.DatetimeIndex(reference_score.index)
        reference_score = reference_score.reindex(
            index=context.windows.val_rankic_dates, columns=context.windows.columns,
        ).astype(np.float64)
        reference_daily_frame = pd.read_csv(
            paths.repo_input(ref["rankic_daily"]), parse_dates=["begin"],
        ).set_index("begin")
        reference_daily = reference_daily_frame[atom_id].reindex(
            context.windows.val_rankic_dates
        ).to_numpy(dtype=np.float64)
        actual_daily = daily.to_numpy(dtype=np.float64)
        tol = cfg["tolerances"]
        grid_step = float(tol["exp33_score_grid_max_abs_delta"])
        observed = {
            "score_delta": s7_rankic.score_max_abs_delta(ours, reference_score),
            "rank_order": s7_rankic.rank_order_parity(
                ours, reference_score, tol=grid_step,
            ),
            "rankic_delta": float(np.max(np.abs(actual_daily - reference_daily))),
            "mean_delta": abs(float(actual_daily.mean()) - float(reference_daily.mean())),
        }
        passed = (
            observed["score_delta"] <= float(tol["exp33_score_grid_max_abs_delta"])
            and observed["rank_order"] >= float(tol["exp33_rank_order_parity_min"])
            and observed["rankic_delta"] <= float(tol["rankic_daily_max_abs_delta"])
            and observed["mean_delta"] <= float(tol["mean_rankic_max_abs_delta"])
        )
        print(f"control: {control} ({atom_id})")
        print(f"max|score delta|: {observed['score_delta']:.17g}")
        print(f"rank-order parity: {observed['rank_order']:.17g}")
        print(f"max|daily RankIC delta|: {observed['rankic_delta']:.17g}")
        print(f"|mean RankIC delta|: {observed['mean_delta']:.17g}")
        if control == "base_K347_equal_rank":
            strong_membership = _identity_membership(
                context.universe.strong_fids, context.factor_stats,
            )
            strong_scores = [s7_composite.build_composite(
                context.centered_ranks, strong_membership, representative,
                dates=context.windows.val_rankic_dates, secids=context.windows.columns,
            ) for representative in cfg["axes"]["representative"]]
            identity_delta = max(
                s7_rankic.score_max_abs_delta(strong_scores[0], item)
                for item in strong_scores[1:]
            )
            strong_daily = s7_rankic.daily_rankic(
                strong_scores[0], context.target, context.windows.val_rankic_dates,
                config_id="strong_K263_equal_rank",
            )["rankic"]
            print("diagnostic strong_K263_equal_rank (no published reference): "
                  f"three-representative max delta={identity_delta:.17g}, "
                  f"n_bars={int(np.isfinite(strong_daily).sum())}, "
                  f"mean={float(strong_daily.mean()):.17g}")
        print(f"status: {'PASS' if passed else 'BLOCKED'}")
        return EXIT_OK if passed else EXIT_PREFLIGHT_BLOCKED
    except (data_mod.DataContractError, s7_composite.S7CompositeError,
            s7_rankic.S7RankICError, OSError, ValueError, KeyError) as exc:
        print(f"parity-rankic BLOCKED: {exc}", file=sys.stderr)
        return EXIT_PREFLIGHT_BLOCKED


# ---------------------------------------------------------------------------
# разбор аргументов
# ---------------------------------------------------------------------------

def build_parser(cfg_axes: dict) -> argparse.ArgumentParser:
    """Единый интерфейс §6; состав осей приходит из config.json."""
    parser = argparse.ArgumentParser(
        prog="clasters_research/run.py",
        description="кластеризация strong=263 факторов: план и пользовательские команды",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_axes(target: argparse.ArgumentParser, *, with_k: bool = True) -> None:
        target.add_argument("--algorithm", choices=list(cfg_axes["algorithm"]),
                            help="алгоритм основной решётки")
        if with_k:
            target.add_argument("--k", type=int, choices=list(cfg_axes["k"]),
                                help="один уровень K")
        target.add_argument("--representative", choices=list(cfg_axes["representative"]),
                            help="одно правило представителя")

    p_list = sub.add_parser("list", help="показать план, входы и пути; ничего не считать")
    add_axes(p_list)
    p_list.add_argument("--cells", action="store_true", help="напечатать все config_id")
    p_list.add_argument("--json", action="store_true", help="машиночитаемый вывод")

    p_preflight = sub.add_parser(
        "preflight", help="S2: проверить входы и построить общий FIT-кэш (только пользователь)"
    )
    p_preflight.add_argument(
        "--force-rebuild", action="store_true",
        help="не использовать совместимый кэш, а построить геометрию заново",
    )
    p_preflight.add_argument(
        "--skip-wide-hashes", action="store_true",
        help="не хешировать 347 parquet; результат получает WARN и не годится для U0",
    )

    p_ari_data = sub.add_parser(
        "prepare-ari-data",
        help="S6: один раз построить 20 bootstrap-реплик FIT для ARI_data (только пользователь)",
    )
    p_ari_data.add_argument(
        "--force-rebuild", action="store_true",
        help="перестроить совместимый ARI-data кэш вместо повторного использования",
    )

    p_parity = sub.add_parser(
        "parity-rankic", help="S7: read-only parity одного equal-rank контроля exp33",
    )
    p_parity.add_argument(
        "--control", required=True,
        choices=["base_K347_equal_rank", "exp33_icir_K30", "strong_K263_equal_rank"],
    )

    p_status = sub.add_parser("status", help="состояние прогона (S9)")
    p_status.add_argument("--algorithm", choices=list(cfg_axes["algorithm"]))
    p_status.add_argument("--run-id")

    p_run = sub.add_parser("run", help="полный прогон одного алгоритма (S9)")
    add_axes(p_run)
    p_run.add_argument("--dry-run", action="store_true", help="показать план клеток и выйти")
    p_run.add_argument("--force", action="store_true",
                       help="не перетирает готовый результат, а создаёт новый run_id (S9)")

    p_discover = sub.add_parser("discover", help="сетка методов с переменным K (S9)")
    p_discover.add_argument("--algorithm", choices=list(grid.DISCOVERY_ALGORITHMS))
    p_discover.add_argument("--representative", choices=list(cfg_axes["representative"]))
    p_discover.add_argument("--dry-run", action="store_true",
                            help="показать план клеток и выйти")

    p_report = sub.add_parser("report", help="сводка по готовым результатам (S11)")
    p_report.add_argument("--algorithm", choices=list(cfg_axes["algorithm"]))
    p_report.add_argument("--available", action="store_true",
                          help="собрать отчёт по всем готовым атомам")
    from clasters.cpcv_cli import add_parser
    add_parser(sub)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI; коды возврата описаны в config.cli.exit_codes."""
    try:
        cfg = config_mod.load()
    except (OSError, ValueError) as exc:
        print(f"не читается clasters_research/config.json: {exc}", file=sys.stderr)
        return EXIT_INVALID_CONFIG

    parser = build_parser(cfg["axes"])
    args = parser.parse_args(argv)

    try:
        if args.command.startswith("cpcv-"):
            from clasters.cpcv_cli import dispatch
            try:
                return dispatch(args, cfg)
            except (ValueError, OSError, RuntimeError) as exc:
                print(f"CPCV BLOCKED: {exc}", file=sys.stderr)
                return EXIT_PREFLIGHT_BLOCKED
        if args.command == "list":
            return cmd_list(args)
        if args.command == "preflight":
            return cmd_preflight(args)
        if args.command == "prepare-ari-data":
            return cmd_prepare_ari_data(args)
        if args.command == "parity-rankic":
            return cmd_parity_rankic(args)
        if args.command in ("run", "discover"):
            if not args.algorithm:
                parser.error(f"{args.command} требует --algorithm: "
                             "неявного режима «все алгоритмы» нет (§6)")
            return cmd_run(args) if args.command == "run" else cmd_discover(args)
        if args.command == "status":
            return cmd_status(args)
        return cmd_not_implemented(args, args.command)
    except paths.PathGuardError as exc:
        print(f"path guard: {exc}", file=sys.stderr)
        return EXIT_PATH_GUARD


if __name__ == "__main__":
    raise SystemExit(main())
