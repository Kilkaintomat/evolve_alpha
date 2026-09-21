#!/usr/bin/env python
"""Стадия 2 задачи В-1 (В-1.3): проверка, что эволюция не видела вырезанных баров.

Проверка идёт по ПАСПОРТУ прогона, а не по текущему окружению: смысл в том, чтобы
задним числом доказать утверждение о конкретном архиве, а не о том, как удобно
выставлены переменные сейчас.

Четыре прогона проверок:

  1. паспорт — в run_meta.json есть непустой блок fit_exclude; если он ссылается на
     манифест розыгрыша, sha256 манифеста совпадает с записанным;
  2. панель — build_context() под окружением паспорта не содержит ни одного бара дыр,
     а сами дыры в полной панели ЕСТЬ (иначе вырез вырезал пустоту и ничего не доказывает);
  3. окно допуска — keep_exclude_windows на той же панели даёт непустой набор баров,
     и он не пересекается с тем, что видела эволюция;
  4. код кандидатов — статический скан leakcheck по всем факторам архива (--archive):
     ни один не импортирует foundation/panel_loader/splits, то есть добраться до
     вырезанных баров в обход панели кандидат не мог.

Прогон 4 требует собранного архива (scripts/build_experiment.py) и пропускается, если
каталога нет.

Выход: отчёт в stdout и JSON в experiments/exp_<N>/fit_exclude_check.json.
Код возврата 1, если хотя бы одна проверка провалилась.

    PYTHONPATH=src .venv/bin/python scripts/check_fit_exclude.py --exp 40
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _bootstrap_env(meta: dict, panel_dir: str | None) -> dict:
    """Восстановить ALPHA_* прогона ДО импорта foundation (константы читаются на импорте)."""
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    cutout = meta.get("fit_exclude") or {}
    os.environ["ALPHA_FIT_EXCLUDE"] = str(cutout.get("spec") or "")
    os.environ["ALPHA_FIT_EXCLUDE_EMBARGO"] = str(cutout.get("embargo_bars", 0))
    fitness_end = meta.get("fitness_end")
    if fitness_end is not None:
        os.environ["ALPHA_FITNESS_END"] = str(fitness_end)
    os.environ["ALPHA_PANEL_DIR"] = str(panel_dir or meta.get("panel_dir") or "data/panel")
    contract = meta.get("contract_dir")
    if contract and not Path(contract).is_dir():
        fallback = ROOT / "src" / "alpha_factors_run" / f"exp{meta.get('exp_id')}"
        contract = str(fallback) if fallback.is_dir() else None
    if contract:
        os.environ["ALPHA_HELPER_DIR"] = contract
    return meta


def _sha_dates(dates) -> str:
    import pandas as pd

    idx = pd.DatetimeIndex(dates).sort_values()
    return hashlib.sha256("\n".join(str(d.date()) for d in idx).encode()).hexdigest()


#: как называется файл кода кандидата в разных каталогах: build_experiment.py кладёт
#: strategy.py в all_elites/, export_selected.py — factor.py в selected*/.
CANDIDATE_CODE_NAMES = ("factor.py", "strategy.py")


def scan_archive(arch: Path) -> tuple[int, list[str]]:
    """Статический скан утечки по всем файлам кода кандидатов каталога.

    Возвращает число просканированных файлов и список нарушений. Число возвращается
    отдельно намеренно: пустой каталог и чистый каталог это разные вещи, и решать,
    считать ли пустоту успехом, должен вызывающий.
    """
    sys.path.insert(0, str(ROOT / "src"))
    from factor_research.leakcheck import scan_source

    paths = sorted({p for name in CANDIDATE_CODE_NAMES for p in arch.rglob(name)})
    bad: list[str] = []
    for path in paths:
        findings = scan_source(path.read_text())
        if findings:
            bad.append(f"{path.parent.name}: {findings[0]}")
    return len(paths), bad


def main() -> int:
    ap = argparse.ArgumentParser(description="проверка невидимости выреза (В-1.3)")
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--panel", default=None, help="переопределить каталог панели")
    ap.add_argument("--archive", default=None,
                    help="каталог факторов для статического скана "
                         "(дефолт experiments/exp_<N>/all_elites)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    exp_dir = ROOT / "experiments" / f"exp_{args.exp}"
    meta_path = exp_dir / "run_meta.json"
    if not meta_path.exists():
        print(f"FATAL: нет {meta_path}", file=sys.stderr)
        return 1
    meta = _bootstrap_env(json.loads(meta_path.read_text()), args.panel)
    sys.path.insert(0, str(ROOT / "src"))
    helper = os.environ.get("ALPHA_HELPER_DIR")
    if helper:
        sys.path.insert(0, helper)

    import pandas as pd  # noqa: E402
    from foundation.panel_loader import load_panel  # noqa: E402
    from foundation.splits import (exclude_windows_from_env, hidden_mask,  # noqa: E402
                                   in_windows, keep_exclude_windows)
    import alpha_factors.context as ctx  # noqa: E402

    checks: list[dict] = []

    def record(name: str, ok: bool, detail: str, **extra) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail, **extra})
        print(f"[{'OK  ' if ok else 'FAIL'}] {name}: {detail}")

    # --- 1. паспорт ------------------------------------------------------------------
    cutout = meta.get("fit_exclude") or {}
    spec = (cutout.get("spec") or "").strip()
    record("passport.fit_exclude", bool(spec),
           f"spec={spec[:80] + '…' if len(spec) > 80 else spec or '<пусто>'}, "
           f"окон={cutout.get('n_windows')}, эмбарго={cutout.get('embargo_bars')}")
    if not spec:
        print("паспорт не содержит выреза: проверять нечего, прогон шёл на полном окне",
              file=sys.stderr)

    manifest = cutout.get("manifest")
    if manifest:
        mp = Path(manifest)
        if not mp.is_absolute():
            mp = ROOT / mp
        if mp.exists():
            got = hashlib.sha256(mp.read_bytes()).hexdigest()
            record("passport.manifest_sha256", got == cutout.get("manifest_sha256"),
                   f"{mp} -> {got[:12]}… (в паспорте {str(cutout.get('manifest_sha256'))[:12]}…)")
        else:
            record("passport.manifest_sha256", False, f"манифест {mp} не найден")

    windows = exclude_windows_from_env()

    # --- 2. панель -------------------------------------------------------------------
    full = load_panel(ctx.FITNESS_PARTITION, include_warmup=True)  # type: ignore[arg-type]
    full_begins = pd.DatetimeIndex(full.index.get_level_values("begin"))
    holes_in_full = int(in_windows(full_begins, windows).sum()) if windows else 0
    record("panel.holes_exist", holes_in_full > 0 if windows else True,
           f"в полной панели {holes_in_full} строк внутри дыр")

    seen = ctx.build_context()
    seen_begins = pd.DatetimeIndex(seen.index.get_level_values("begin"))
    leaked = int(in_windows(seen_begins, windows).sum()) if windows else 0
    record("panel.no_hole_bars", leaked == 0,
           f"в панели кандидата {leaked} строк внутри дыр "
           f"({len(seen)} строк, {seen_begins.nunique()} баров)")

    seen_dates = pd.DatetimeIndex(seen_begins.unique()).sort_values()
    print(f"       отпечаток панели, которую видели кандидаты: {_sha_dates(seen_dates)}")

    # --- 3. окно допуска -------------------------------------------------------------
    if windows:
        gate = keep_exclude_windows(full, windows)
        gate_dates = pd.DatetimeIndex(
            gate.index.get_level_values("begin").unique()).sort_values()
        overlap = len(gate_dates.intersection(seen_dates))
        record("gate.nonempty", len(gate_dates) > 0,
               f"окно допуска из дыр: {len(gate_dates)} баров, {len(gate)} строк")
        record("gate.disjoint_from_seen", overlap == 0,
               f"пересечение с барами эволюции: {overlap} баров")
        # Панель кандидата обрезана ещё и справа по FITNESS_END (П-7), поэтому вычитать
        # окно допуска из ВСЕЙ панели нельзя: разница включит бары после конца окна
        # обучения и не имеет отношения к эмбарго. Считаем ровно на том отрезке, который
        # эволюция вообще могла увидеть, и сверяем состав побарно.
        emb = int(cutout.get("embargo_bars", 0) or 0)
        axis = pd.DatetimeIndex(full_begins.unique()).sort_values()
        if ctx.FITNESS_END:
            axis = axis[axis <= pd.Timestamp(ctx.FITNESS_END)]
        expected = axis[~hidden_mask(axis, windows, embargo_bars=emb)]
        extra = len(seen_dates.difference(expected))
        missing = len(pd.DatetimeIndex(expected).difference(seen_dates))
        record("panel.matches_expected_span", extra == 0 and missing == 0,
               f"окно обучения {axis[0].date()}..{axis[-1].date()}: ожидалось "
               f"{len(expected)} баров при эмбарго {emb}, у кандидата {len(seen_dates)}; "
               f"лишних {extra}, недостающих {missing}")
        holes_in_fit = int(in_windows(axis, windows).sum())
        record("panel.holes_cut_from_fit_span", holes_in_fit > 0,
               f"из окна обучения вырезано {len(axis) - len(expected)} баров "
               f"({holes_in_fit} внутри дыр, остальное эмбарго); дыр целиком за окном "
               f"обучения: {len(windows) - sum(1 for lo, _ in windows if lo <= axis[-1])}")

    # --- 4. код кандидатов -----------------------------------------------------------
    arch = Path(args.archive) if args.archive else exp_dir / "all_elites"
    if arch.is_dir():
        n, bad = scan_archive(arch)
        # Ноль просканированных файлов это не «нарушений нет», а «проверка не работала».
        # Так и было до 08.09.2026: искался только factor.py, который заводит
        # export_selected в selected*/, а build_experiment кладёт в all_elites/
        # strategy.py — на архиве прогона проверка отчитывалась «ОК» вхолостую.
        record("archive.static_scan", bool(n) and not bad,
               f"{n} факторов просканировано, нарушений {len(bad)}"
               + (f"; первое: {bad[0]}" if bad else "")
               + ("" if n else f"; в {arch} нет ни factor.py, ни strategy.py"))
    else:
        print(f"[skip] archive.static_scan: нет каталога {arch}")

    ok = all(c["ok"] for c in checks)
    out = Path(args.out) if args.out else exp_dir / "fit_exclude_check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "exp": args.exp,
        "spec": spec,
        "embargo_bars": cutout.get("embargo_bars", 0),
        "seen_bars": int(len(seen_dates)),
        "seen_dates_sha256": _sha_dates(seen_dates),
        "passed": ok,
        "checks": checks,
    }, ensure_ascii=False, indent=1))
    print(f"\n{'ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ' if ok else 'ЕСТЬ ПРОВАЛЕННЫЕ ПРОВЕРКИ'}; отчёт: {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
