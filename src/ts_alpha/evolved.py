"""Каталог признаков ts_alpha из факторов, допущенных эволюцией.

Третий источник признаков рядом с features.py (сиды пула alpha_448) и
tsnative.py (собственная история имени): признаком становится код фактора,
прошедший гейты стадии 2 в прогоне серии. Пишется тот же каталог, который ждут
стадии драйвера run_ts_alpha.py, поэтому стадии tune..report идут без правок:

    features/seed_<fid>.parquet   float32, маска вселенной оценивания
    features/manifest.json        формат features.build_feature_cache
    ranking/seed_ranks.csv        coverage, rank_ic, rank_icir, ic_tstat, ts_ic
    ranking/top100.json           список признаков, его читает _top_seeds
    exp_features_meta.json        паспорт набора, включая |ts_ic| набора

Префикс seed_ в имени файла обязателен: ranking.rank_seeds_fit глобит
seed_*.parquet, и на нём же считается диагностика ts_ic. Вердикт валидности из
validation_report.json к эволюционным факторам не применим (их там нет), поэтому
select_top не вызывается: отбор уже сделали гейты стадии 2, здесь остаётся только
порог покрытия бейзлайна.
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.universe import apply_universe, liquid_mask

from .ranking import rank_seeds_fit

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENTS = ROOT / "experiments"

# состояние, наследуемое воркерами через fork (Linux start method), как в features.py
_PANEL: pd.DataFrame | None = None
_COLUMNS: pd.Index | None = None
_OUT_DIR: Path | None = None


def factor_files(exp: int, source: str = "selected") -> dict[str, Path]:
    """fid -> файл с кодом фактора.

    ``selected`` берёт всё, что допустила стадия 2 (selected/<fid>/factor.py
    побайтово равен all_elites/<fid>/strategy.py). ``library`` берёт библиотеку
    стадии 3, то есть подмножество допущенных, ограниченное сверху.
    """
    base = EXPERIMENTS / f"exp_{exp}"
    if source == "selected":
        return {d.name: d / "factor.py"
                for d in sorted((base / "selected").iterdir())
                if d.is_dir() and (d / "factor.py").is_file()}
    if source == "library":
        lib = json.loads(
            (base / "champion" / "research_metrics.json").read_text())["library"]
        return {fid: base / "all_elites" / fid / "strategy.py" for fid in sorted(lib)}
    raise ValueError(f"неизвестный источник факторов: {source}")


def _entrypoint(code: str):
    ns: dict = {}
    exec(compile(code, "<factor>", "exec"), ns)
    return ns["entrypoint"]


def compute_factor(code: str, panel: pd.DataFrame,
                   columns: pd.Index | None = None) -> pd.DataFrame:
    """Вайд фактора (begin x secid), маскированный вселенной оценивания."""
    if columns is None:
        columns = panel["ret"].unstack("secid").columns
    F = _entrypoint(code)(panel)
    if isinstance(F, pd.Series):
        F = F.unstack("secid")
    F = F.astype(float).reindex(columns=columns)
    return apply_universe(F, panel)


def _worker(item: tuple[str, str]) -> tuple[str, str, float]:
    fid, path_str = item
    try:
        F = compute_factor(Path(path_str).read_text(), _PANEL, _COLUMNS)
        mask = liquid_mask(_PANEL).reindex(index=F.index, columns=F.columns,
                                          fill_value=False)
        cov = (F.notna() & mask).sum(axis=1) / mask.sum(axis=1).replace(0, np.nan)
        coverage = float(cov.dropna().mean() or 0.0)
        F.astype("float32").to_parquet(_OUT_DIR / f"seed_{fid}.parquet")
        return fid, "ok", coverage
    except Exception as exc:  # noqa: BLE001 - один фактор не роняет набор
        return fid, f"error: {type(exc).__name__}: {exc}", 0.0


def _finite(x) -> float | None:
    v = float(x)
    return v if np.isfinite(v) else None


def build_evolved_cache(panel: pd.DataFrame, exp: int, out_root: Path, *,
                        source: str = "selected", procs: int = 8,
                        coverage_min: float = 0.5) -> dict:
    """Посчитать и сохранить признаки прогона exp; вернуть паспорт набора."""
    global _PANEL, _COLUMNS, _OUT_DIR
    files = factor_files(exp, source)
    fdir = out_root / "features"
    fdir.mkdir(parents=True, exist_ok=True)

    _PANEL = panel
    _COLUMNS = panel["ret"].unstack("secid").columns
    _OUT_DIR = fdir

    manifest_path = fdir / "manifest.json"
    results: dict[str, dict] = {}
    if manifest_path.is_file():
        results = json.loads(manifest_path.read_text()).get("seeds", {})

    todo = [(fid, str(p)) for fid, p in files.items()
            if not (fdir / f"seed_{fid}.parquet").is_file()]
    if todo:
        if procs <= 1:
            rows = [_worker(it) for it in todo]
        else:
            with ProcessPoolExecutor(max_workers=procs) as ex:
                rows = list(ex.map(_worker, todo, chunksize=4))
        for fid, status, coverage in rows:
            results[f"seed_{fid}"] = {"status": status, "coverage": coverage}

    for fid in files:                    # признаки, посчитанные прошлым запуском
        stem = f"seed_{fid}"
        if stem not in results and (fdir / f"{stem}.parquet").is_file():
            results[stem] = {"status": "ok", "coverage": None}

    manifest = {
        "pool": f"exp_{exp}/{source}",
        "n_files": len(files),
        "n_ok": sum(1 for r in results.values() if r["status"] == "ok"),
        "seeds": results,
    }
    manifest_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))

    rdir = out_root / "ranking"
    rdir.mkdir(parents=True, exist_ok=True)
    ranks = rank_seeds_fit(fdir, panel, coverage_min=coverage_min)
    ranks.to_csv(rdir / "seed_ranks.csv")
    keep = sorted(ranks.index[(ranks["coverage"] >= coverage_min)
                              & ranks["rank_icir"].notna()])

    run_meta = json.loads(
        (EXPERIMENTS / f"exp_{exp}" / "run_meta.json").read_text())
    fitness, book = run_meta.get("fitness"), run_meta.get("fitness_book")
    (rdir / "top100.json").write_text(json.dumps({
        "criterion": (f"факторы прогона exp_{exp}, источник {source} "
                      f"(фитнес {fitness}, книга {book}), coverage >= {coverage_min}"),
        "validity": ("отбор сделали гейты стадии 2 прогона; вердикт "
                     "validation_report.json пула сидов к ним не применим"),
        "k": len(keep), "seeds": keep}, indent=1, ensure_ascii=False))

    sub = ranks.loc[keep]
    info = {
        "exp": exp,
        "source": source,
        "fitness": fitness,
        "fitness_book": book,
        "contract_dir": run_meta.get("contract_dir"),
        "n_factors": len(files),
        "n_ok": manifest["n_ok"],
        "n_features": len(keep),
        "dropped": sorted(set(ranks.index) - set(keep)),
        "eval_protocol": EVAL_PROTOCOL.fingerprint(),
        "ts_ic_abs_mean": _finite(sub["ts_ic"].abs().mean()),
        "ts_ic_abs_median": _finite(sub["ts_ic"].abs().median()),
        "ts_ic_abs_max": _finite(sub["ts_ic"].abs().max()),
        "ts_ic_mean": _finite(sub["ts_ic"].mean()),
        "rank_icir_abs_mean": _finite(sub["rank_icir"].abs().mean()),
        "rank_icir_abs_median": _finite(sub["rank_icir"].abs().median()),
        "rank_ic_abs_mean": _finite(sub["rank_ic"].abs().mean()),
        "coverage_mean": _finite(sub["coverage"].mean()),
    }
    (out_root / "exp_features_meta.json").write_text(
        json.dumps(info, indent=1, ensure_ascii=False))
    return info
