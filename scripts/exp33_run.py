#!/usr/bin/env python
"""exp33: драйвер стадий З-0…З-5 предрегистрации `docs/protocol/exp33_feature_pruning.md`.

Атом = (arm, set_id); стадия — место публикации, но не часть идентичности вычисления
(§20), поэтому семь `equal_rank x icir-K` из З-2 переиспользуются в З-3, а не считаются
второй раз. Прогон прерываем и возобновляем: `ledger.jsonl` хранит по записи на атом с
отпечатком входов, и обычный запуск досчитывает только отсутствующее.

Два окна, и они различаются на два бара — это главное, обо что спотыкается читатель:
  книжное окно  VAL 2023-01-01..2024-12-31, 510 баров — на нём считается
                simulate_beta_neutral и все портфельные метрики;
  окно RankIC   trim_window_tail(VAL), первые 508 из тех же 510 баров (П-7).
Композит при этом строится на всех 3009 барах train_val: книга B2 набирается с 2013
года и режется по net только в конце, иначе net PnL не сойдётся с архивом.

Панель читается как `train_val`, `ALPHA_PARTITION` не выставляется (§15); бары 2025+
не загружаются. Архивные файлы, которые сами содержат 2025+, режутся по 2024-12-31
сразу на чтении.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp33_run.py --stage all --arms all --dry-run
    PYTHONPATH=src .venv/bin/python scripts/exp33_run.py --stage z1 --arms equal_rank,ic_blend
    PYTHONPATH=src .venv/bin/python scripts/exp33_run.py --stage all --arms all
    PYTHONPATH=src .venv/bin/python scripts/exp33_run.py --stage z4 --arms yetirank --force
"""
from __future__ import annotations

import argparse
import inspect
import json
import os
import pickle
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import exp33_feature_sets as fs

STAGES = ("z0", "z1", "z2", "z3", "z4", "z5")
FLUSH_EVERY = 25
REPEAT_ARM = "lightgbm_repeat"     # гейт детерминизма LightGBM (приёмка З-1, п.2)
ETA_WARN = (0.5, 2.0)              # §20.1: предупреждение по арму вне этого коридора


# ---------------------------------------------------------------------------
# окружение
# ---------------------------------------------------------------------------

def bootstrap() -> dict:
    """Паспорт exp_22 в переменные окружения. ALPHA_PARTITION НЕ выставляется (§15).

    Порядок обязателен: `foundation.universe`, `foundation.splits` и
    `factor_portfolio.beta_neutral` читают свои ALPHA_* на импорте, поэтому все
    тяжёлые импорты идут ПОСЛЕ этого вызова.
    """
    meta = json.loads(fs.RUN_META.read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    contract = meta.get("contract_dir")
    if contract and not Path(contract).is_dir():
        fallback = fs.ROOT / "src" / "alpha_factors_run" / "exp22"
        contract = str(fallback) if fallback.is_dir() else None
    if contract:
        os.environ["ALPHA_HELPER_DIR"] = contract
        sys.path.insert(0, contract)
    os.environ["ALPHA_PANEL_DIR"] = str(fs.PANEL_DIR)
    os.environ.pop("ALPHA_PARTITION", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        os.environ[var] = str(fs.THREADS)
    sys.path.insert(0, str(fs.ROOT / "src"))
    sys.path.insert(0, str(fs.ROOT / "scripts"))
    meta["_sha256"] = fs.sha256_file(fs.RUN_META)
    return meta


def assert_frozen_combiner() -> None:
    """Проверить утверждения §6 о текущей реализации, а не предполагать их."""
    from factor_portfolio.combiner import Combiner

    for name in ("_fit_lambdarank", "_fit_catboost_rank"):
        if "sample_weight" in inspect.getsource(getattr(Combiner, name)):
            raise SystemExit(f"Combiner.{name} принимает sample_weight — §6 говорит обратное")


# ---------------------------------------------------------------------------
# контекст прогона
# ---------------------------------------------------------------------------

@dataclass
class Ctx:
    """Всё, что считается один раз и живёт до конца прогона."""
    panel: object
    panel_fit: object
    fwd: object
    fwd_fit: object
    dates: object
    fit_dates: object
    val_book_dates: object
    val_rankic_dates: object
    wides: dict
    fids: list
    signs: dict
    sign_source: dict
    arms: dict
    library_fingerprint: str
    _x_all: object = None
    _xy_fit: object = field(default=None, repr=False)

    @property
    def grid_columns(self) -> list:
        return list(self.wides[self.fids[0]].columns)

    def arm_params(self, arm: str) -> dict:
        return dict(self.arms["arms"][arm]["params"])

    def x_all(self):
        """Длинная матрица (begin, secid) x 347 фич на всех барах train_val."""
        import pandas as pd

        if self._x_all is None:
            self._x_all = pd.DataFrame(
                {fid: self.wides[fid].stack(future_stack=True) for fid in self.fids})
        return self._x_all

    def xy_fit(self):
        """Обучающая пара FIT: те же строки, что даёт `run_stage3._train_xy`."""
        from foundation.splits import TRAIN_END

        if self._xy_fit is None:
            x = self.x_all()
            y = self.fwd.stack(future_stack=True).reindex(x.index)
            keep = y.notna() & (x.index.get_level_values(0) <= TRAIN_END)
            self._xy_fit = (x[keep], y[keep])
        return self._xy_fit


def _copy_wides(panel_stop) -> None:
    """Своя копия вайдов: архивный кэш, срезанный по 2024-12-31, плюс wides.sha256 (E1).

    Пересчитывать вайды нельзя: расхождение с архивным значением уронило бы приёмку
    З-1 неотличимо от ошибки комбайнера. Копия делает каталог самодостаточным.
    """
    import pandas as pd

    fs.WIDES.mkdir(parents=True, exist_ok=True)
    manifest = fs.WIDES.parent / "wides.sha256"
    fids = fs.library_fids()
    built = 0
    for fid in fids:
        dst = fs.WIDES / f"{fid}.parquet"
        if dst.is_file():
            continue
        wide = pd.read_parquet(fs.WIDES_SRC / f"{fid}.parquet")
        wide.index = pd.DatetimeIndex(wide.index)
        wide = wide.loc[:panel_stop]
        if wide.index.max() > panel_stop:
            raise SystemExit(f"{fid}: срез вайда не сработал, max {wide.index.max()}")
        wide.index.name, wide.columns.name = "begin", "secid"
        wide.to_parquet(dst)
        built += 1
    if built or not manifest.is_file():
        fs.write_atomic(manifest, json.dumps(
            {fid: fs.sha256_file(fs.WIDES / f"{fid}.parquet") for fid in fids},
            ensure_ascii=False, indent=0))
    print(f"вайды: {len(fids)} в {fs.WIDES.relative_to(fs.ROOT)} ({built} скопировано)",
          flush=True)


def _fit_signs(wides, fwd_fit, fit_dates, fids) -> tuple[dict, dict]:
    """Знаки sign(ICIR) на FIT — код `scripts/backtest.py`, включая запасное правило.

    Возвращает знаки и источник каждого (`icir` | `mean_ic` | `default`): протокол
    требует сверки с архивом, а для неё нужно видеть, какая ветка сработала.
    """
    from factor_research.ic_metrics import ic_series, icir

    signs, source = {}, {}
    for fid in fids:
        f_fit = wides[fid].reindex(index=fit_dates, columns=fwd_fit.columns)
        v = float(icir(f_fit, fwd_fit, method="spearman"))
        src = "icir"
        if v != v:
            v = float(ic_series(f_fit, fwd_fit, method="spearman").mean())
            src = "mean_ic"
        if v != v:
            src = "default"
        signs[fid] = 1.0 if (v != v or v >= 0) else -1.0
        source[fid] = src
    return signs, source


def build_context() -> Ctx:
    import pandas as pd

    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel

    arms_path = fs.OUT / "arms.json"
    if not arms_path.is_file():
        raise SystemExit("нет arms.json — сначала "
                         "`scripts/exp33_feature_sets.py --manifest arms`")
    arms = json.loads(arms_path.read_text())

    panel = load_panel("train_val")
    begin = panel.index.get_level_values("begin")
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    val_stop = pd.Timestamp(fs.VAL_END)
    _copy_wides(min(dates.max(), val_stop))

    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    fwd = target.shift(-EVAL_PROTOCOL.boundary_skip_bars)

    fit_dates = trim_window_tail(dates[(dates >= fs.FIT_START) & (dates <= fs.FIT_END)])
    val_book_dates = dates[(dates >= fs.VAL_START) & (dates <= fs.VAL_END)]
    val_rankic_dates = trim_window_tail(val_book_dates)

    fids = fs.library_fids()
    wides = {}
    for fid in fids:
        wide = pd.read_parquet(fs.WIDES / f"{fid}.parquet")
        wide.index = pd.DatetimeIndex(wide.index)
        wide.index.name, wide.columns.name = "begin", "secid"
        wides[fid] = wide

    # ВАЖЕН порядок: сначала срез по fit_dates, потом сдвиг — так считает
    # `scripts/backtest.py`, и только так знаки FIT совпадают с архивными.
    fwd_fit = target.loc[fit_dates].shift(-EVAL_PROTOCOL.boundary_skip_bars)
    signs, sign_source = _fit_signs(wides, fwd_fit, fit_dates, fids)
    ctx = Ctx(panel=panel, panel_fit=panel[begin <= pd.Timestamp(fs.FIT_END)], fwd=fwd,
              fwd_fit=fwd_fit, dates=dates, fit_dates=fit_dates,
              val_book_dates=val_book_dates, val_rankic_dates=val_rankic_dates,
              wides=wides, fids=fids, signs=signs, sign_source=sign_source,
              arms=arms, library_fingerprint=fs.library_fingerprint(fids))
    print(f"панель train_val: {dates.min().date()}..{dates.max().date()}, {len(dates)} баров; "
          f"FIT {len(fit_dates)}, книга VAL {len(val_book_dates)}, "
          f"RankIC VAL {len(val_rankic_dates)}", flush=True)
    return ctx


# ---------------------------------------------------------------------------
# композиты и оценка атома
# ---------------------------------------------------------------------------

def equal_rank_composite(ctx: Ctx, fids: list[str]):
    """Формула П-21: центрированный pct-rank, равные модули 1/K, знак FIT.

    Суммирование через `add(fill_value=0.0)` и финальный `fillna(0.0)` — это §5
    «пропуск отдельной фичи даёт нулевой вклад». На full_K347 обе операции
    холостые (у каждой клетки VAL значение есть минимум у 11 факторов), поэтому
    побитовый паритет с архивом не задет.
    """
    n = len(fids)
    comp = None
    for fid in fids:
        r = ctx.wides[fid].rank(axis=1, pct=True)
        term = (r.sub(r.mean(axis=1), axis=0)) * (ctx.signs[fid] / n)
        comp = term if comp is None else comp.add(term, fill_value=0.0)
    return comp.fillna(0.0)


def learned_composite(ctx: Ctx, arm: str, fids: list[str]):
    """Один fit на FIT и предсказание на всех барах train_val."""
    from factor_portfolio.combiner import Combiner

    x_fit, y_fit = ctx.xy_fit()
    cmb = Combiner(mode=arm, params=ctx.arm_params(arm), seed=fs.MODEL_SEED,
                   feature_norm=fs.FEATURE_NORM)
    cmb.fit(x_fit[fids], y_fit, recency_halflife=fs.RECENCY_HALFLIFE)
    if cmb.mode != arm:
        raise RuntimeError(f"{arm}: фолбэк в {cmb.mode} — это ошибка атома (§6)")
    scores = cmb.predict(ctx.x_all()[fids])
    scores.index.names = ["begin", "secid"]
    return scores.unstack("secid"), cmb


def _check_grid(ctx: Ctx, scores) -> None:
    """§15: одна сетка публикации у всех рук, без NaN и inf."""
    import numpy as np

    if list(scores.columns) != ctx.grid_columns or len(scores.index) != len(ctx.val_book_dates):
        raise RuntimeError(f"score grid {scores.shape} не совпал с общей сеткой "
                           f"({len(ctx.val_book_dates)}, {len(ctx.grid_columns)})")
    if not np.isfinite(scores.to_numpy()).all():
        raise RuntimeError("в score-матрице есть NaN или inf")


def evaluate_atom(ctx: Ctx, arm: str, fids: list[str]):
    """Композит, дневной RankIC, книга B2 и метрики одного атома."""
    import numpy as np

    from factor_portfolio.beta_neutral import simulate_beta_neutral
    from factor_research import exp_stats
    from foundation.annualization import ANNUAL_BARS
    from foundation.scoring import calmar_from_path

    if arm == "equal_rank":
        comp, cmb = equal_rank_composite(ctx, fids), None
    else:
        comp, cmb = learned_composite(ctx, arm, fids)

    scores = comp.loc[ctx.val_book_dates]
    _check_grid(ctx, scores)
    rankic = exp_stats.daily_rankic(comp, ctx.fwd, ctx.val_rankic_dates)

    res = simulate_beta_neutral(comp, ctx.panel, sim_start=fs.VAL_START, sim_stop=fs.VAL_END,
                                top_k=fs.TOP_K, n_drop=fs.N_DROP)
    net = res.net
    path = (1.0 + net).cumprod().to_numpy()
    raw = net.to_numpy()
    downside = raw[raw < 0]
    n_days = max(len(path), 1)
    m = res.metrics
    row = {
        "mean_rankic": float(rankic.mean()),
        "rankic_ir": float(rankic.mean() / rankic.std(ddof=1)),
        "pos_rankic_days": float((rankic > 0).mean()),
        "n_bars_book": int(len(net)),
        "n_bars_rankic": int(rankic.notna().sum()),
        "net_pnl": float(m["net_pnl"]),
        "cagr": float(path[-1] ** (ANNUAL_BARS / n_days) - 1.0),
        "sharpe": float(m["sharpe"]),
        "sortino": (float(raw.mean() / downside.std(ddof=1) * np.sqrt(ANNUAL_BARS))
                    if downside.size > 2 and float(downside.std(ddof=1)) > 1e-12
                    else float("nan")),
        "calmar": float(calmar_from_path(path)),
        "max_drawdown": float(m["max_drawdown"]),
        "turnover_ann": float(m["turnover_ann"]),
        "realized_beta": float(m["realized_beta"]),
        "realized_beta_tstat": float(m["realized_beta_tstat"]),
        "signal_retention": float(m["signal_retention"]),
    }
    return row, rankic, scores, cmb


# ---------------------------------------------------------------------------
# журнал (§20)
# ---------------------------------------------------------------------------

def fingerprint(*, importance: bool, library: str) -> dict:
    from foundation.eval_protocol import EVAL_PROTOCOL

    return {
        "panel": fs.PANEL_DIR.name,
        "library": library[:8],
        "primary_sets_sha256": fs.read_sha(fs.OUT / "feature_sets_primary.json"),
        "importance_sets_sha256": (fs.read_sha(fs.OUT / "feature_sets_importance.json")
                                   if importance else None),
        "arms_sha256": fs.read_sha(fs.OUT / "arms.json"),
        "protocol_sha256": fs.sha256_file(fs.PROTOCOL),
        "eval_protocol": EVAL_PROTOCOL.fingerprint(),
    }


def read_ledger() -> dict:
    if not fs.LEDGER.is_file():
        return {}
    out = {}
    for line in fs.LEDGER.read_text().splitlines():
        if line.strip():
            rec = json.loads(line)
            out[(rec["arm"], rec["set_id"])] = rec
    return out


def write_ledger(records: dict) -> None:
    """Переписывание целиком через временный файл и os.replace (§20)."""
    body = "".join(json.dumps(records[key], ensure_ascii=False) + "\n"
                   for key in sorted(records))
    fs.write_atomic(fs.LEDGER, body)


def fp_matches(rec: dict, want: dict, *, importance: bool) -> bool:
    """Совпадение применимых полей отпечатка (§20).

    У primary-атомов importance-хеш равен null, и его последующее появление не
    инвалидирует З-1…З-4, поэтому это поле сверяется только у importance-атомов.
    """
    got = rec.get("fp") or {}
    keys = set(want) - {"importance_sets_sha256"}
    if importance:
        keys.add("importance_sets_sha256")
    return all(got.get(k) == want[k] for k in keys)


# ---------------------------------------------------------------------------
# публикация артефактов стадии (§19)
# ---------------------------------------------------------------------------

PUBLISH = {                       # stage -> (scores, models, internals)
    "z1": (True, True, True),
    "z2": (True, False, False),
    "z3": (True, True, True),
    "z4": (False, False, True),
    "z5": (True, True, True),
}


@dataclass
class Stage:
    """Буферы metrics.csv / rankic_daily.csv / internals.csv одной стадии."""
    name: str
    rows: dict = field(default_factory=dict)
    rankic: dict = field(default_factory=dict)
    internals: dict = field(default_factory=dict)

    @property
    def dir(self) -> Path:
        return fs.STAGE_DIR[self.name]

    def load(self) -> None:
        import pandas as pd

        path = self.dir / "metrics.csv"
        if path.is_file():
            self.rows = {r["atom_id"]: r for r in pd.read_csv(path).to_dict("records")}
        path = self.dir / "rankic_daily.csv"
        if path.is_file():
            df = pd.read_csv(path, parse_dates=["begin"]).set_index("begin")
            self.rankic = {c: df[c] for c in df.columns}
        path = self.dir / "internals.csv"
        if path.is_file():
            self.internals = {r["atom_id"]: r for r in pd.read_csv(path).to_dict("records")}

    def has(self, atom_id: str) -> bool:
        return atom_id in self.rows and atom_id in self.rankic

    def flush(self) -> None:
        import pandas as pd

        self.dir.mkdir(parents=True, exist_ok=True)
        if self.rows:
            frame = pd.DataFrame([self.rows[k] for k in sorted(self.rows)])
            fs.write_atomic(self.dir / "metrics.csv", frame.to_csv(index=False))
        if self.rankic:
            frame = pd.DataFrame({k: self.rankic[k] for k in sorted(self.rankic)})
            frame.index.name = "begin"
            fs.write_atomic(self.dir / "rankic_daily.csv", frame.to_csv())
        if self.internals:
            frame = pd.DataFrame([self.internals[k] for k in sorted(self.internals)])
            fs.write_atomic(self.dir / "internals.csv", frame.to_csv(index=False))


def atom_id(arm: str, sid: str) -> str:
    return f"{arm}__{sid}"


# ---------------------------------------------------------------------------
# план стадий
# ---------------------------------------------------------------------------

def load_sets() -> dict:
    """Наборы из обоих манифестов в один словарь set_id -> запись."""
    out = {}
    for name in ("feature_sets_primary.json", "feature_sets_importance.json"):
        path = fs.OUT / name
        if path.is_file():
            for rec in json.loads(path.read_text())["sets"]:
                out[rec["set_id"]] = rec
    return out


def plan(stage: str, sets: dict) -> list[tuple[str, str]]:
    """Атомы стадии в порядке исполнения."""
    full = fs.set_id("full", fs.K_FULL)
    if stage == "z1":
        return [(arm, full) for arm in fs.ARM_NAMES] + [(REPEAT_ARM, full)]
    if stage == "z2":
        # ровно 700 урезанных наборов primary-манифеста: importance-наборы появляются
        # позже и в З-2 не входят (§З-2, §З-5)
        return [("equal_rank", sid) for sid, rec in sets.items()
                if sid != full and rec["rule"] in ("random",) + fs.SELECTORS]
    if stage == "z3":
        return [(arm, fs.set_id("icir", k)) for arm in fs.ARM_NAMES for k in fs.K_LEVELS]
    if stage == "z4":
        return [(arm, fs.set_id("random", k, seed))
                for arm in fs.LEARNED_ARMS for k in fs.PAIRED_K
                for seed in range(fs.PAIRED_SEEDS)]
    if stage == "z5":
        return [("yetirank", fs.set_id(rule, k))
                for rule in ("importance", "sharpe", "calmar") for k in fs.K_LEVELS]
    raise ValueError(stage)


def full_seconds() -> dict:
    """Модель стоимости: оценки §10 до З-1, измеренные full-times после."""
    path = fs.STAGE_DIR["z1"] / "timing.json"
    if path.is_file():
        return json.loads(path.read_text())["full_seconds"]
    return dict(fs.FULL_SECONDS)


def predict_seconds(arm: str, k: int, table: dict) -> float:
    """cost(K) = full * (0.3 + 0.7*K/347) (§10)."""
    base = table.get(arm.replace("_repeat", ""), 60.0)
    return float(base) * (0.3 + 0.7 * k / fs.K_FULL)


# ---------------------------------------------------------------------------
# З-0
# ---------------------------------------------------------------------------

def run_z0(ctx: Ctx) -> None:
    """Предполётная диагностика FIT: модели не обучаются (§З-0)."""
    import numpy as np
    import pandas as pd

    from factor_portfolio.beta_neutral import simulate_beta_neutral
    from factor_portfolio.combiner import _xs_zscore
    from factor_research import exp_stats
    from factor_research.ic_metrics import _xs_corr
    from foundation.annualization import ANNUAL_BARS
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.scoring import calmar_from_path

    out = fs.STAGE_DIR["z0"]
    out.mkdir(parents=True, exist_ok=True)
    fids, wides = ctx.fids, ctx.wides
    fwd_fit = ctx.fwd_fit

    # --- дневные ряды: RankIC и net одиночной книги, каждый считается ОДИН раз -------
    ic_path, book_path = out / "factor_rankic_fit.parquet", out / "factor_books_fit.parquet"
    if ic_path.is_file() and book_path.is_file():
        ic_wide = pd.read_parquet(ic_path)
        book_wide = pd.read_parquet(book_path)
        ic_wide.index, book_wide.index = (pd.DatetimeIndex(ic_wide.index),
                                          pd.DatetimeIndex(book_wide.index))
    else:
        ics, nets = {}, {}
        for i, fid in enumerate(fids, 1):
            f_fit = wides[fid].reindex(index=ctx.fit_dates, columns=fwd_fit.columns)
            ics[fid] = _xs_corr(f_fit, fwd_fit, method="spearman").reindex(ctx.fit_dates)
            signed = wides[fid] * ctx.signs[fid]
            res = simulate_beta_neutral(signed, ctx.panel_fit, sim_start=fs.FIT_START,
                                        sim_stop=fs.FIT_END, top_k=fs.TOP_K, n_drop=fs.N_DROP)
            nets[fid] = res.net
            if i % 25 == 0 or i == len(fids):
                print(f"  З-0 ряды: {i}/{len(fids)}", flush=True)
        ic_wide, book_wide = pd.DataFrame(ics), pd.DataFrame(nets)
        ic_wide.to_parquet(ic_path)
        book_wide.to_parquet(book_path)

    # --- статистики факторов на FIT --------------------------------------------------
    sign_source = ctx.sign_source
    archive_signs = json.loads(fs.ARCHIVE_SIGNS.read_text())
    listed = ctx.panel["ret"].unstack("secid").loc[ctx.fit_dates].notna()
    stats = []
    for fid in fids:
        ic = ic_wide[fid]
        net = book_wide[fid]
        cover = wides[fid].reindex(index=ctx.fit_dates, columns=listed.columns).notna()
        stats.append({
            "fid": fid,
            "mean_rankic": float(ic.mean()), "abs_mean_rankic": abs(float(ic.mean())),
            "sd_rankic": float(ic.std(ddof=1)),
            "icir": float(ic.mean() / ic.std(ddof=1)),
            "abs_icir": abs(float(ic.mean() / ic.std(ddof=1))),
            "sign_fit": ctx.signs[fid], "sign_source": sign_source[fid],
            "sign_matches_archive": bool(ctx.signs[fid] == float(archive_signs[fid])),
            "sharpe_b2": float(net.mean() / net.std(ddof=1) * np.sqrt(ANNUAL_BARS)),
            "calmar_b2": float(calmar_from_path((1.0 + net).cumprod().to_numpy())),
            "n_bars": int(ic.notna().sum()),
            "coverage": float((cover & listed).to_numpy().sum() / max(listed.to_numpy().sum(), 1)),
        })
    stats_df = pd.DataFrame(stats)
    mismatched = stats_df.loc[~stats_df["sign_matches_archive"], "fid"].tolist()
    fs.write_atomic(out / "factor_stats.csv", stats_df.to_csv(index=False))
    if mismatched:
        raise SystemExit(f"знаки FIT разошлись с архивом у {len(mismatched)} факторов: "
                         f"{mismatched[:10]} — остановка и разбор (A1)")
    print(f"  factor_stats.csv: {len(stats_df)} факторов, знаки совпали с архивом", flush=True)

    # Порядок для top-K каждой статистики. У RankIC берётся МОДУЛЬ, как у ICIR:
    # знак в этом контуре применяется отдельно (sign(ICIR) на FIT), поэтому силу
    # фактора измеряет |mean RankIC|, а не значение со знаком. Протокол правила
    # top-K для mean RankIC не задаёт — это диагностика §7.1, не селектор §7.
    stat_cols = {"icir": "abs_icir", "mean_rankic": "abs_mean_rankic",
                 "sharpe": "sharpe_b2", "calmar": "calmar_b2"}
    by_fid = stats_df.set_index("fid")

    # --- половины FIT ----------------------------------------------------------------
    mid = pd.Timestamp("2019-01-01")
    halves = {}
    for tag in ("h1", "h2"):
        ic_h = ic_wide[ic_wide.index < mid] if tag == "h1" else ic_wide[ic_wide.index >= mid]
        net_h = (book_wide[book_wide.index < mid] if tag == "h1"
                 else book_wide[book_wide.index >= mid])
        halves[tag] = pd.DataFrame({
            # signed нужен согласованности знака, abs — порядку top-K
            "mean_rankic": ic_h.mean(),
            "abs_mean_rankic": ic_h.mean().abs(),
            "abs_icir": (ic_h.mean() / ic_h.std(ddof=1)).abs(),
            "sharpe_b2": net_h.mean() / net_h.std(ddof=1) * np.sqrt(ANNUAL_BARS),
            "calmar_b2": {fid: calmar_from_path((1.0 + net_h[fid]).cumprod().to_numpy())
                          for fid in fids},
        })

    def _top(series, k):
        return set(series.sort_values(ascending=False).index[:k])

    reliability = {
        "fit_window": [fs.FIT_START, fs.FIT_END],
        "fit_bars": int(len(ctx.fit_dates)),
        "fit_dates_sha256": fs.sha256_text(
            json.dumps([str(d.date()) for d in ctx.fit_dates])),
        "halves": {"h1": ["2014-01-01", "2018-12-31"], "h2": ["2019-01-01", "2022-12-31"]},
        "spearman_full_rank_halves": {
            stat: float(halves["h1"][col].corr(halves["h2"][col], method="spearman"))
            for stat, col in stat_cols.items()},
        "jaccard_topk_halves": {
            stat: {str(k): len(_top(halves["h1"][col], k) & _top(halves["h2"][col], k)) /
                   len(_top(halves["h1"][col], k) | _top(halves["h2"][col], k))
                   for k in fs.K_LEVELS}
            for stat, col in stat_cols.items()},
        "mean_ic_sign_agreement": float(
            (np.sign(halves["h1"]["mean_rankic"]) == np.sign(halves["h2"]["mean_rankic"])).mean()),
        "bootstrap": {"block": fs.BOOT_BLOCK, "n_boot": fs.FIT_BOOT_N,
                      "seed": fs.FIT_BOOT_SEED,
                      "borderline_zone": [fs.BORDERLINE_LO, fs.BORDERLINE_HI],
                      "note": "блочный ресэмплинг ряда доходностей разрушает фактический "
                              "эпизод просадки, поэтому bootstrap-Calmar — грубая величина; "
                              "§7.1 и объявляет Calmar грубым концом градиента"},
    }

    # --- общий блочный ресэмплинг FIT (C1) -------------------------------------------
    common = ic_wide.index.intersection(book_wide.index)
    ic_m = ic_wide.loc[common].to_numpy(dtype=float).T          # (347, T)
    net_m = book_wide.loc[common].to_numpy(dtype=float).T
    idx = exp_stats.block_index_matrix(len(common), block=fs.BOOT_BLOCK,
                                       n_boot=fs.FIT_BOOT_N, seed=fs.FIT_BOOT_SEED)
    counts = {stat: {k: np.zeros(len(fids)) for k in fs.K_LEVELS} for stat in stat_cols}
    jac = {stat: {k: [] for k in fs.K_LEVELS} for stat in stat_cols}
    full_top = {stat: {k: set(_top(by_fid[col], k)) for k in fs.K_LEVELS}
                for stat, col in stat_cols.items()}
    for b in range(fs.FIT_BOOT_N):
        take = idx[b]
        ic_b, net_b = ic_m[:, take], net_m[:, take]
        values = {
            "mean_rankic": np.nanmean(ic_b, axis=1),
            "icir": np.abs(np.nanmean(ic_b, axis=1) / np.nanstd(ic_b, axis=1, ddof=1)),
            "sharpe": net_b.mean(axis=1) / net_b.std(axis=1, ddof=1) * np.sqrt(ANNUAL_BARS),
            "calmar": np.array([calmar_from_path(np.cumprod(1.0 + row)) for row in net_b]),
        }
        for stat, v in values.items():
            order = np.argsort(-np.nan_to_num(v, nan=-np.inf), kind="stable")
            for k in fs.K_LEVELS:
                counts[stat][k][order[:k]] += 1.0
                chosen = {fids[i] for i in order[:k]}
                jac[stat][k].append(len(chosen & full_top[stat][k]) /
                                    len(chosen | full_top[stat][k]))
        if (b + 1) % 200 == 0:
            print(f"  З-0 bootstrap: {b + 1}/{fs.FIT_BOOT_N}", flush=True)

    rows = []
    for stat, col in stat_cols.items():
        for k in fs.K_LEVELS:
            p = counts[stat][k] / fs.FIT_BOOT_N
            for i, fid in enumerate(fids):
                rows.append({"statistic": stat, "K": k, "fid": fid,
                             "p_include_topK": float(p[i]),
                             "in_topK_full": fid in full_top[stat][k],
                             "in_topK_h1": fid in _top(halves["h1"][col], k),
                             "in_topK_h2": fid in _top(halves["h2"][col], k)})
    stability = pd.DataFrame(rows)
    stability.to_parquet(out / "selection_stability.parquet", index=False)

    borderline = {stat: {str(k): float(((stability.statistic == stat) & (stability.K == k) &
                                        (stability.p_include_topK > fs.BORDERLINE_LO) &
                                        (stability.p_include_topK < fs.BORDERLINE_HI)).sum())
                         for k in fs.K_LEVELS} for stat in stat_cols}
    reliability["bootstrap_jaccard_with_full_topk"] = {
        stat: {str(k): float(np.mean(jac[stat][k])) for k in fs.K_LEVELS} for stat in stat_cols}
    reliability["borderline_zone_size"] = borderline

    # --- структура наборов -----------------------------------------------------------
    z = np.vstack([_xs_zscore(wides[fid].loc[ctx.fit_dates]).to_numpy(dtype=float).ravel()
                   for fid in fids])
    corr = np.corrcoef(z)
    del z
    pos = {fid: i for i, fid in enumerate(fids)}
    borderline_fids = {stat: {k: set(stability.loc[
        (stability.statistic == stat) & (stability.K == k) &
        (stability.p_include_topK > fs.BORDERLINE_LO) &
        (stability.p_include_topK < fs.BORDERLINE_HI), "fid"])
        for k in fs.K_LEVELS} for stat in stat_cols}

    sets = load_sets()
    if not sets:
        print("  наборов ещё нет: set_structure.csv будет дописан после "
              "`--manifest primary`", flush=True)
    struct = []
    for rec in sets.values():
        sub = corr[np.ix_([pos[f] for f in rec["fids"]], [pos[f] for f in rec["fids"]])]
        off = np.abs(sub[~np.eye(len(sub), dtype=bool)])
        lam = np.linalg.eigvalsh(sub)
        ref = "icir" if rec["rule"] in ("full", "random") else rec["rule"]
        zone = borderline_fids.get(ref, {}).get(rec["K"], set())
        struct.append({
            "set_id": rec["set_id"], "rule": rec["rule"], "K": rec["K"], "seed": rec["seed"],
            "mean_abs_corr": float(off.mean()), "p90_abs_corr": float(np.quantile(off, 0.9)),
            "max_abs_corr": float(off.max()),
            "effective_rank": float(lam.sum() ** 2 / (lam ** 2).sum()),
            "coverage": float(by_fid.loc[rec["fids"], "coverage"].mean()),
            "borderline_frac": float(len(set(rec["fids"]) & zone) / rec["K"]),
        })
    if struct:
        fs.write_atomic(out / "set_structure.csv",
                        pd.DataFrame(struct).to_csv(index=False))

    # --- проверка порога «>= 6 имён» на VAL (B3) --------------------------------------
    names_per_bar = ctx.fwd.reindex(ctx.val_rankic_dates).notna().sum(axis=1)
    reliability["val_rankic_bars"] = int(len(ctx.val_rankic_dates))
    reliability["val_bars_below_6_names"] = int((names_per_bar < 6).sum())
    reliability["val_min_names_per_bar"] = int(names_per_bar.min())
    fs.write_atomic(out / "reliability.json",
                    json.dumps(reliability, ensure_ascii=False, indent=1, default=float))
    print(f"  reliability.json: баров VAL с <6 именами {reliability['val_bars_below_6_names']}, "
          f"минимум имён в баре {reliability['val_min_names_per_bar']}", flush=True)


# ---------------------------------------------------------------------------
# З-1: приёмка
# ---------------------------------------------------------------------------

def _archive_val_scores(arm: str, val_dates, columns):
    """Архивная score-матрица на окне VAL. Бары 2025+ режутся сразу на чтении (D1)."""
    import pandas as pd

    path = fs.ARCHIVE / f"composite_{fs.ARCHIVE_ARM[arm]}.parquet"
    comp = pd.read_parquet(path)
    comp.index = pd.DatetimeIndex(comp.index)
    comp = comp.loc[:pd.Timestamp(fs.VAL_END)]
    if comp.index.max() > pd.Timestamp(fs.VAL_END):
        raise SystemExit(f"{path}: срез по {fs.VAL_END} не сработал")
    shared = [c for c in columns if c in comp.columns]
    return comp.reindex(index=val_dates)[shared]


def regenerate_anchor(ctx: Ctx, arm: str):
    """Перегенерировать якорь З-1 независимым кодом (амендмент А-1).

    Опубликованный `composite_equal_rank_fit.parquet` не восстанавливается из
    входов репозитория (замер 2026-08-25), поэтому эталоном служит якорь,
    пересчитанный ЗДЕСЬ И СЕЙЧАС из тех же замороженных входов §5, но чужим кодом:

      equal_rank — `pool_composites_fit.exp_composite`, формула свипов;
      ic_blend   — `run_stage3._fit_ladder` + `_composite_on_panel`, тот самый
                   путь, которым считалась архивная гонка комбайнеров.

    Совпадение двух независимых реализаций до бита и есть смысл проверки; сверка
    с файлом, который его собственный генератор не воспроизводит, этого не даёт.
    """
    if arm == "equal_rank":
        from pool_composites_fit import exp_composite

        # Вайды берутся из СВОЕЙ копии, уже срезанной по 2024-12-31: ни одна
        # величина exp33 не должна касаться баров 2025+ (§4).
        return exp_composite(fs.WIDES, ctx.signs, tag="якорь equal_rank")
    import run_stage3 as s3

    x_fit, y_fit = ctx.xy_fit()
    cmb = s3._fit_ladder("ic_blend", {}, xy=(x_fit[ctx.fids], y_fit))
    return s3._composite_on_panel("ladder", ctx.panel, {}, ctx.signs, cmb, wides=ctx.wides)


def acceptance(ctx: Ctx, stage: Stage, repeat_ok: bool | None) -> dict:
    """Приёмка З-1 в редакции амендмента А-1; любой провал — остановка."""
    import numpy as np
    import pandas as pd

    full = fs.set_id("full", fs.K_FULL)
    checks, passed = {}, True
    for arm in ("equal_rank", "ic_blend"):
        ours = pd.read_parquet(stage.dir / "scores" / f"{atom_id(arm, full)}.parquet")
        ours.index = pd.DatetimeIndex(ours.index)
        anchor = regenerate_anchor(ctx, arm).loc[ours.index][ours.columns]
        delta = float(np.abs(ours.to_numpy() - anchor.to_numpy()).max())
        parity = float((ours.rank(axis=1, method="first") ==
                        anchor.rank(axis=1, method="first")).all(axis=1).mean())
        ok = delta <= 1e-12 and parity == 1.0
        passed &= ok
        checks[arm] = {"max_abs_delta_vs_regenerated": delta,
                       "rank_order_parity_vs_regenerated": parity, "passed": bool(ok)}

    # Дельты к ОПУБЛИКОВАННЫМ числам таблицы 3 — измеренная находка, не гейт (А-1).
    findings = {}
    for arm in ("equal_rank", "ic_blend", "lightgbm"):
        ours = pd.read_parquet(stage.dir / "scores" / f"{atom_id(arm, full)}.parquet")
        ours.index = pd.DatetimeIndex(ours.index)
        arch = _archive_val_scores(arm, ours.index, ours.columns)
        published = json.loads(
            (fs.ARCHIVE / f"{fs.ARCHIVE_ARM[arm]}__b2k3n2.json").read_text())["windows"]["val"]
        ref = fs.ARCHIVE_NET_PNL[arm]
        ours_pnl = float(stage.rows[atom_id(arm, full)]["net_pnl"])
        findings[arm] = {
            "max_abs_delta_vs_published": float(
                np.abs(ours[arch.columns].to_numpy() - arch.to_numpy()).max()),
            "rank_order_parity_vs_published": float(
                (ours[arch.columns].rank(axis=1, method="first") ==
                 arch.rank(axis=1, method="first")).all(axis=1).mean()),
            "net_pnl": ours_pnl, "published_net_pnl": ref,
            "net_pnl_delta_pp": 100.0 * (ours_pnl - ref),
            "published_n_days": int(published["n_days"]), "n_days": int(len(ours.index)),
            # п.3 без изменений: сверка с сырым архивом, а не с округлённым текстом
            "reference_matches_raw_archive": abs(float(published["net_pnl"]) - ref) <= 1e-15,
        }
        passed &= findings[arm]["reference_matches_raw_archive"]
        passed &= findings[arm]["published_n_days"] == findings[arm]["n_days"]

    checks["lightgbm_self_consistency"] = {
        "bitwise_identical_on_repeat": repeat_ok, "passed": bool(repeat_ok),
        "note": "сверка с архивным +65.4 % снята (А-1): архивная модель фитилась без "
                "сида (run_stage3.py:218), её значение не воспроизводимая величина"}
    passed &= bool(repeat_ok)
    checks["no_fallback"] = {"passed": True,
                             "note": "фолбэк в ic_blend роняет атом на месте (§6), "
                                     "поэтому досчитанная стадия его исключает"}
    checks["score_grid"] = {"passed": True,
                            "shape": [len(ctx.val_book_dates), len(ctx.grid_columns)],
                            "note": "каждый атом сверяется с общей сеткой в _check_grid"}
    payload = {"amendment": "А-1 к §З-1 (docs/protocol/exp33_amendments.md)",
               "passed": bool(passed), "checks": checks,
               "published_archive_findings": findings,
               "tolerances": {"score_max_abs_delta": 1e-12, "rank_order_parity": 1.0}}
    fs.write_atomic(stage.dir / "reproduction_check.json",
                    json.dumps(payload, ensure_ascii=False, indent=1, default=float))
    return payload


# ---------------------------------------------------------------------------
# исполнение стадий З-1…З-5
# ---------------------------------------------------------------------------

def _reuse_from(sid_atom: str, target: Stage) -> bool:
    """Скопировать строку и колонку RankIC из стадии, где атом уже опубликован (E2)."""
    import pandas as pd

    for other in ("z2", "z1", "z3", "z5", "z4"):
        if other == target.name:
            continue
        path = fs.STAGE_DIR[other] / "metrics.csv"
        if not path.is_file():
            continue
        rows = pd.read_csv(path)
        if sid_atom not in set(rows["atom_id"]):
            continue
        row = rows.set_index("atom_id").loc[sid_atom].to_dict()
        row["atom_id"] = sid_atom
        target.rows[sid_atom] = row
        daily = pd.read_csv(fs.STAGE_DIR[other] / "rankic_daily.csv", parse_dates=["begin"])
        target.rankic[sid_atom] = daily.set_index("begin")[sid_atom]
        return True
    return False


def run_stage(ctx: Ctx, name: str, sets: dict, arms_filter: set[str] | None,
              *, force: bool, dry_run: bool) -> bool:
    """Досчитать отсутствующие атомы стадии. Возвращает False, если приёмка провалена."""
    import numpy as np
    import pandas as pd
    from tqdm import tqdm

    import exp33_internals as internals

    save_scores, save_models, save_internals = PUBLISH[name]
    stage = Stage(name)
    stage.load()
    ledger = read_ledger()
    table = full_seconds()
    atoms = [(arm, sid) for arm, sid in plan(name, sets)
             if arms_filter is None or arm in arms_filter or arm == REPEAT_ARM]

    missing = [sid for _, sid in atoms if sid not in sets]
    if missing:
        raise SystemExit(f"{name}: нет наборов {sorted(set(missing))[:3]}… — "
                         f"сначала создай манифест (`exp33_feature_sets.py`)")

    todo, reuse, timings, repeat_ok = [], [], {}, None
    for arm, sid in atoms:
        aid = atom_id(arm, sid)
        importance = sets[sid]["rule"] == "importance"
        want = fingerprint(importance=importance, library=ctx.library_fingerprint)
        rec = ledger.get((arm, sid))
        done = (not force and rec is not None
                and fp_matches(rec, want, importance=importance))
        if not done:
            todo.append((arm, sid))
        elif arm == REPEAT_ARM or stage.has(aid):
            continue                                   # уже посчитан и опубликован здесь
        elif _reuse_from(aid, stage):
            # атом посчитан в другой стадии: строка переносится копией, счёт не повторяется
            stage.rows[aid]["computed_in_stage"] = rec["stage"]
            reuse.append((arm, sid))
        else:
            todo.append((arm, sid))

    predicted = {(arm, sid): predict_seconds(arm, sets[sid]["K"], table) for arm, sid in todo}
    total = sum(predicted.values())
    print(f"[{name}] атомов всего {len(atoms)}, к расчёту {len(todo)}, "
          f"перенос из другой стадии {len(reuse)}, прогноз {total / 60:.0f} мин", flush=True)
    if dry_run:
        return True
    if reuse:
        stage.flush()

    for sub, need in (("scores", save_scores), ("models", save_models), ("influence", True)):
        if need:
            (stage.dir / sub).mkdir(parents=True, exist_ok=True)

    bar = tqdm(total=total, unit="s", desc=f"{name} (предсказанные секунды)",
               mininterval=0.5, smoothing=0.1, dynamic_ncols=True)
    since_flush = 0
    for arm, sid in todo:
        aid, fids = atom_id(arm, sid), sets[sid]["fids"]
        real_arm = "lightgbm" if arm == REPEAT_ARM else arm
        t0 = time.time()
        row, rankic, scores, cmb = evaluate_atom(ctx, real_arm, fids)
        elapsed = time.time() - t0
        if arm == REPEAT_ARM:
            first = pd.read_parquet(stage.dir / "scores" /
                                    f"{atom_id('lightgbm', sid)}.parquet")
            first.index = pd.DatetimeIndex(first.index)
            repeat_ok = bool(np.array_equal(scores.to_numpy(), first.to_numpy()))
        else:
            row.update({"atom_id": aid, "stage": name, "arm": arm, "set_id": sid,
                        "rule": sets[sid]["rule"], "K": sets[sid]["K"],
                        "seed": sets[sid]["seed"], "computed_in_stage": name,
                        "seconds": round(elapsed, 2),
                        "predicted_seconds": round(predicted[(arm, sid)], 2)})
            stage.rows[aid] = row
            stage.rankic[aid] = rankic
            xy = None
            if real_arm == "elasticnet":
                x_fit, y_fit = ctx.xy_fit()
                xy = (x_fit[fids], y_fit)
            inf = internals.influence_record(real_arm, cmb, fids, signs=ctx.signs, xy=xy)
            fs.write_atomic(stage.dir / "influence" / f"{aid}.json",
                            json.dumps(inf, ensure_ascii=False, default=float))
            if save_internals:
                stage.internals[aid] = {"atom_id": aid, "arm": arm, "set_id": sid,
                                        "K": sets[sid]["K"],
                                        **{k: inf[k] for k in ("n_used", "n_eff", "hhi",
                                                               "top1_share", "top5_share",
                                                               "top10_share")},
                                        **inf["model_fields"]}
            if save_scores:
                scores.to_parquet(stage.dir / "scores" / f"{aid}.parquet")
            if save_models and cmb is not None:
                (stage.dir / "models" / f"{aid}.pkl").write_bytes(pickle.dumps(cmb))
        timings.setdefault(arm, []).append((elapsed, predicted[(arm, sid)]))
        if arm != REPEAT_ARM and sets[sid]["K"] == fs.K_FULL:
            table[real_arm] = elapsed

        ledger[(arm, sid)] = {
            "stage": name, "arm": arm, "set_id": sid, "status": "done",
            "seconds": round(elapsed, 2), "predicted": round(predicted[(arm, sid)], 2),
            "fp": fingerprint(importance=sets[sid]["rule"] == "importance",
                              library=ctx.library_fingerprint)}
        write_ledger(ledger)
        since_flush += 1
        if since_flush >= FLUSH_EVERY:
            stage.flush()
            since_flush = 0
        bar.update(predicted[(arm, sid)])
    bar.close()
    stage.flush()

    for arm, pairs in timings.items():
        actual = sum(p[0] for p in pairs)
        expect = sum(p[1] for p in pairs)
        ratio = actual / expect if expect else 1.0
        if not ETA_WARN[0] <= ratio <= ETA_WARN[1]:
            print(f"  ВНИМАНИЕ {arm}: факт/прогноз = {ratio:.2f} "
                  f"({actual:.0f}с против {expect:.0f}с)", flush=True)

    if name == "z1":
        fs.write_atomic(stage.dir / "timing.json", json.dumps(
            {"full_seconds": {a: float(s) for a, s in table.items()},
             "source": "измерено на full_K347 в З-1"}, ensure_ascii=False, indent=1))
        report = acceptance(ctx, stage, repeat_ok)
        print(f"[z1] приёмка: {'ПРОЙДЕНА' if report['passed'] else 'ПРОВАЛЕНА'}", flush=True)
        for arm, chk in report["checks"].items():
            print(f"  {arm}: {json.dumps(chk, ensure_ascii=False, default=float)}", flush=True)
        return bool(report["passed"])
    if name == "z2":
        import exp33_report

        verdict = exp33_report.primary_verdict()
        print(f"[z2] первичный вердикт: {verdict['outcome']} "
              f"(p_plus={verdict['p_plus']:.3f}, "
              f"CI=[{verdict['ci95_low']:+.6f}, {verdict['ci95_high']:+.6f}])", flush=True)
    return True


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="драйвер стадий exp33")
    ap.add_argument("--stage", default="all", help="all | " + " | ".join(STAGES))
    ap.add_argument("--arms", default="all", help="all | перечень армов через запятую")
    ap.add_argument("--dry-run", action="store_true", help="проверить план, ничего не писать")
    ap.add_argument("--force", action="store_true", help="пересчитать выбранные атомы")
    args = ap.parse_args(argv)

    stages = list(STAGES) if args.stage == "all" else [args.stage]
    for name in stages:
        if name not in STAGES:
            raise SystemExit(f"неизвестная стадия '{name}' (есть: {', '.join(STAGES)})")
    arms_filter = None
    if args.arms != "all":
        arms_filter = {a.strip() for a in args.arms.split(",") if a.strip()}
        unknown = arms_filter - set(fs.ARM_NAMES)
        if unknown:
            raise SystemExit(f"неизвестные армы: {sorted(unknown)}")

    meta = bootstrap()
    assert_frozen_combiner()
    from foundation.eval_protocol import EVAL_PROTOCOL

    print(f"exp33: панель {fs.PANEL_DIR.name}, паспорт exp_22 {meta['_sha256'][:16]}, "
          f"ALPHA_PARTITION={os.environ.get('ALPHA_PARTITION', 'не задан')}", flush=True)
    print(f"  EVAL_PROTOCOL {EVAL_PROTOCOL.fingerprint()}", flush=True)

    ctx = build_context()
    print(f"  библиотека base {ctx.library_fingerprint[:16]}, {len(ctx.fids)} факторов; "
          f"книга B2 top_k={fs.TOP_K} n_drop={fs.N_DROP}", flush=True)

    for name in stages:
        if name == "z0":
            if args.dry_run:
                print("[z0] --dry-run: предполётная диагностика не считается", flush=True)
                continue
            run_z0(ctx)
            continue
        sets = load_sets()
        if not sets:
            raise SystemExit("нет манифестов наборов — "
                             "`exp33_feature_sets.py --manifest primary`")
        if not run_stage(ctx, name, sets, arms_filter, force=args.force, dry_run=args.dry_run):
            raise SystemExit(f"{name}: приёмка провалена, продолжение запрещено (§15)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
