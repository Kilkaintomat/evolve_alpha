#!/usr/bin/env python
"""Комбайнеры v2 серии Э-3: скользящий контур train-100 / val-30 / test-30, шаг 30.

Протокол окна (задан пользователем 07-30):
  train-100  фитятся ТОЛЬКО веса модели и препроцессинг (кросс-секционный z-score,
             импутация NaN->0, StandardScaler по столбцам train-окна);
  val-30     Optuna (15 трейлов) подбирает гиперпараметры, у бустингов число деревьев
             через ранний стоп; на каждом трейле веса переобучаются заново на train-100;
             целевая метрика подбора: средний дневной rank IC прогноза на val-30;
  test-30    обученная модель с выбранными гиперпараметрами только предсказывает,
             прогнозы пишутся в OOS, окно сдвигается на 30.
Хвосты train и val укорачиваются на skip=2 бара (таргет последних баров лежит в
следующем окне). NN-руки (lstm/gru/alstm) идут БЕЗ Optuna: фиксированные
гиперпараметры, число эпох по раннему стопу на val-30.

Из конкатенации OOS-прогнозов собирается матрица скорингов, по ней считаются карты
с перезапуском книги: FULL (весь OOS-период), VAL 2023-2024, TEST 2025+, книги B1
(close) и B2. Библиотека — champion (cap 100), та же, что у комбайнеров v1.

Требует ВСКРЫТОГО холдаута (панель train_val_test): скрипт отказывает, если
experiments/exp_<N>/test/UNLOCKED_ONCE.flag отсутствует.

    PYTHONPATH=src .venv/bin/python scripts/series_combiners_wf.py --exp 21 --arms ml

Выход: experiments/comparison_e3/combiners_wf/exp_<N>/<arm>.json + daily csv
+ hp_journal (подобранные гиперпараметры по окнам).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TRAIN_BARS = 100
VAL_BARS = 30
TEST_BARS = 30
STEP = 30
N_TRIALS = 15
ML_ARMS = ["equal_rank", "ic_blend", "ridge", "elasticnet", "lightgbm",
           "xgboost", "logreg", "lambdarank"]
NN_ARMS = ["lstm", "gru", "alstm"]


def _bootstrap_env(exp: int) -> dict:
    meta = json.loads((ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ.setdefault(key, str(val))
    if meta.get("fitness_book"):
        os.environ.setdefault("ALPHA_FITNESS_BOOK", str(meta["fitness_book"]))
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        os.environ.setdefault("ALPHA_HELPER_DIR", contract)
    os.environ["ALPHA_PARTITION"] = "test"
    return meta


def main() -> None:  # noqa: PLR0915 - один связный конвейер
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--arms", default="ml", help="ml | nn | all | перечень через запятую")
    ap.add_argument("--out", default="experiments/comparison_e3/combiners_wf")
    ap.add_argument("--cache", default="experiments/comparison_e3/wides_cache")
    ap.add_argument("--n-trials", type=int, default=N_TRIALS)
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()

    flag = ROOT / "experiments" / f"exp_{args.exp}" / "test" / "UNLOCKED_ONCE.flag"
    if not flag.is_file():
        raise SystemExit(f"холдаут exp_{args.exp} не вскрыт ({flag} нет): сначала фаза 4")

    meta = _bootstrap_env(args.exp)
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
              "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(v, str(args.threads))
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))

    import numpy as np
    import pandas as pd
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    import run_stage3 as s3

    from foundation.panel_loader import load_panel
    from foundation.splits import SIM_START, GATE_START, GATE_END, TEST_START
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.market_series import ic_target
    from foundation.tz_walkforward import FULL_GRID, run_walkforward
    from factor_portfolio.beta_neutral import simulate_beta_neutral
    from factor_portfolio.combiner import _xs_zscore

    arms = {"ml": list(ML_ARMS), "nn": list(NN_ARMS), "all": ML_ARMS + NN_ARMS}.get(
        args.arms, [a.strip() for a in args.arms.split(",") if a.strip()])

    exp_dir = s3.EXPERIMENTS / f"exp_{args.exp}"
    champ = json.loads((exp_dir / "champion" / "research_metrics.json").read_text())
    library: list[str] = champ["library"]
    code_by_id = {fid: (exp_dir / "all_elites" / fid / "strategy.py").read_text()
                  for fid in library}
    out_dir = ROOT / args.out / f"exp_{args.exp}"
    out_dir.mkdir(parents=True, exist_ok=True)

    # --- данные: вайды, z-скоры, таргет на ПОЛНОЙ панели --------------------
    t0 = time.time()
    panel = load_panel("train_val_test", include_warmup=True)
    cdir = ROOT / args.cache / f"exp_{args.exp}" / "train_val_test"
    cdir.mkdir(parents=True, exist_ok=True)
    wides: dict[str, pd.DataFrame] = {}
    for fid, code in code_by_id.items():
        p = cdir / f"{fid}.parquet"
        if p.is_file():
            w = pd.read_parquet(p)
            w.index = pd.DatetimeIndex(w.index)
        else:
            w = s3._factor_wide(code, panel)
            w.to_parquet(p)
        wides[fid] = w

    ret = panel["ret"].unstack("secid")
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = target.shift(-skip)                      # dates x secids

    dates = ret.index
    secids = list(ret.columns)
    fids = list(wides)
    # куб z-скоров (даты x бумаги x факторы): препроцессинг кросс-секции по бару
    # не зависит от окна, поэтому считается один раз
    cube = np.empty((len(dates), len(secids), len(fids)), dtype=np.float32)
    feat_any = np.zeros((len(dates), len(secids)), dtype=bool)
    for j, fid in enumerate(fids):
        z = _xs_zscore(wides[fid]).reindex(index=dates, columns=secids)
        cube[:, :, j] = z.values.astype(np.float32)
        feat_any |= np.isfinite(wides[fid].reindex(index=dates, columns=secids).values)
    cube = np.nan_to_num(cube, nan=0.0)
    y = fwd.reindex(index=dates, columns=secids).values.astype(np.float64)
    valid = np.isfinite(y)
    print(f"данные: {len(dates)} баров x {len(secids)} бумаг x {len(fids)} факторов "
          f"({time.time() - t0:.0f}с)")

    # --- окна ----------------------------------------------------------------
    lookback = TRAIN_BARS + VAL_BARS
    i0 = max(int(dates.searchsorted(SIM_START)) - lookback, 0)
    windows = []
    i = i0
    while i + lookback < len(dates):
        windows.append((i, i + TRAIN_BARS, i + lookback,
                        min(i + lookback + TEST_BARS, len(dates))))
        i += STEP
    print(f"окон: {len(windows)}; OOS {dates[windows[0][2]]:%Y-%m-%d} .. {dates[-1]:%Y-%m-%d}")

    def flat(sl_lo: int, sl_hi: int, trim: int = 0):
        """(X, y, day_index) валидных точек окон [sl_lo, sl_hi - trim)."""
        hi = sl_hi - trim
        m = valid[sl_lo:hi]
        t_idx, s_idx = np.nonzero(m)
        X = cube[sl_lo:hi].reshape(hi - sl_lo, len(secids), len(fids))[t_idx, s_idx]
        return X, y[sl_lo:hi][m], t_idx

    def day_ic(pred: np.ndarray, yy: np.ndarray, t_idx: np.ndarray) -> float:
        """Средний дневной spearman IC прогноза."""
        df = pd.DataFrame({"d": t_idx, "p": pred, "y": yy})
        ics = df.groupby("d").apply(
            lambda g: g["p"].rank().corr(g["y"].rank()) if len(g) > 4 else np.nan,
            include_groups=False)
        return float(np.nanmean(ics.values)) if len(ics) else float("nan")

    # --- ML-руки: fit(params) -> model.predict ------------------------------
    from sklearn.linear_model import Ridge, ElasticNet, LogisticRegression
    from sklearn.preprocessing import StandardScaler
    import lightgbm as lgb
    import xgboost as xgb

    def fit_predict(arm: str, params: dict, tr, va, te_X):
        """Веса на train-100, ранний стоп бустингов по val-30; прогноз на te_X."""
        Xt, yt, _ = tr
        Xv, yv, _ = va
        scaler = StandardScaler().fit(Xt)
        Xt_s, Xv_s, Xe_s = scaler.transform(Xt), scaler.transform(Xv), scaler.transform(te_X)
        if arm == "ridge":
            m = Ridge(alpha=params["alpha"], fit_intercept=False).fit(Xt_s, yt)
            return m.predict(Xe_s), None
        if arm == "elasticnet":
            m = ElasticNet(alpha=params["alpha"], l1_ratio=params["l1_ratio"],
                           fit_intercept=False, max_iter=2000).fit(Xt_s, yt)
            return m.predict(Xe_s), None
        if arm == "logreg":
            yb = (yt > 0).astype(int)
            if len(np.unique(yb)) < 2:
                return np.zeros(len(Xe_s)), None
            m = LogisticRegression(C=params["C"], fit_intercept=False,
                                   max_iter=500).fit(Xt_s, yb)
            return m.predict_proba(Xe_s)[:, 1], None
        if arm == "lightgbm":
            m = lgb.LGBMRegressor(objective="regression", n_estimators=500,
                                  num_leaves=params["num_leaves"],
                                  learning_rate=params["learning_rate"],
                                  min_child_samples=params["min_child_samples"],
                                  subsample=params["subsample"], subsample_freq=1,
                                  colsample_bytree=params["colsample"],
                                  reg_lambda=params["reg_lambda"], verbose=-1,
                                  n_jobs=args.threads)
            m.fit(Xt, yt, eval_set=[(Xv, yv)],
                  callbacks=[lgb.early_stopping(30, verbose=False)])
            return m.predict(te_X), int(m.best_iteration_ or 500)
        if arm == "xgboost":
            m = xgb.XGBRegressor(objective="reg:squarederror", n_estimators=500,
                                 max_depth=params["max_depth"],
                                 learning_rate=params["learning_rate"],
                                 min_child_weight=params["min_child_weight"],
                                 subsample=params["subsample"],
                                 colsample_bytree=params["colsample"],
                                 reg_lambda=params["reg_lambda"],
                                 early_stopping_rounds=30, n_jobs=args.threads,
                                 verbosity=0)
            m.fit(Xt, yt, eval_set=[(Xv, yv)], verbose=False)
            return m.predict(te_X), int(m.best_iteration + 1)
        if arm == "lambdarank":
            _, _, t_tr = tr
            _, _, t_va = va
            grp_t = np.bincount(t_tr)
            grp_v = np.bincount(t_va)
            lab = pd.Series(yt).groupby(t_tr).rank(pct=True).values
            lab = np.clip((np.nan_to_num(lab, nan=0.5) * 5).astype(int), 0, 4)
            lab_v = pd.Series(yv).groupby(t_va).rank(pct=True).values
            lab_v = np.clip((np.nan_to_num(lab_v, nan=0.5) * 5).astype(int), 0, 4)
            m = lgb.LGBMRanker(objective="lambdarank", n_estimators=300,
                               num_leaves=params["num_leaves"],
                               learning_rate=params["learning_rate"],
                               min_child_samples=params["min_child_samples"],
                               verbose=-1, n_jobs=args.threads)
            m.fit(Xt, lab, group=grp_t[grp_t > 0],
                  eval_set=[(Xv, lab_v)], eval_group=[grp_v[grp_v > 0]],
                  eval_at=[10], callbacks=[lgb.early_stopping(30, verbose=False)])
            return m.predict(te_X), int(m.best_iteration_ or 300)
        raise ValueError(arm)

    def space(arm: str, trial: "optuna.Trial") -> dict:
        if arm == "ridge":
            return {"alpha": trial.suggest_float("alpha", 1e-3, 1e3, log=True)}
        if arm == "elasticnet":
            return {"alpha": trial.suggest_float("alpha", 1e-6, 1e-1, log=True),
                    "l1_ratio": trial.suggest_float("l1_ratio", 0.0, 1.0)}
        if arm == "logreg":
            return {"C": trial.suggest_float("C", 1e-3, 1e3, log=True)}
        if arm in ("lightgbm", "xgboost"):
            common = {"learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
                      "subsample": trial.suggest_float("subsample", 0.5, 1.0),
                      "colsample": trial.suggest_float("colsample", 0.5, 1.0),
                      "reg_lambda": trial.suggest_float("reg_lambda", 1e-2, 1e2, log=True)}
            if arm == "lightgbm":
                return common | {"num_leaves": trial.suggest_int("num_leaves", 3, 31),
                                 "min_child_samples": trial.suggest_int("min_child_samples", 5, 50)}
            return common | {"max_depth": trial.suggest_int("max_depth", 2, 6),
                             "min_child_weight": trial.suggest_int("min_child_weight", 5, 50)}
        if arm == "lambdarank":
            return {"num_leaves": trial.suggest_int("num_leaves", 3, 31),
                    "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
                    "min_child_samples": trial.suggest_int("min_child_samples", 5, 50)}
        return {}

    def run_arm_ml(arm: str) -> tuple[np.ndarray, list[dict]]:
        """OOS-прогнозы по всем окнам + журнал гиперпараметров."""
        oos = np.full((len(dates), len(secids)), np.nan, dtype=np.float64)
        journal = []
        for w, (a, b, c, d) in enumerate(windows):
            tr = flat(a, b, trim=skip)
            va = flat(b, c, trim=skip)
            te_m = np.ones((d - c, len(secids)), dtype=bool)
            t_te, s_te = np.nonzero(te_m)
            te_X = cube[c:d].reshape(d - c, len(secids), len(fids))[t_te, s_te]
            if len(tr[0]) < 200 or len(va[0]) < 60:
                continue
            best_params: dict = {}
            if arm == "equal_rank":
                # знак rank IC фактора на train-100, равные веса рангов
                preds = np.zeros(len(te_X))
                Xt, yt, t_tr = tr
                for j in range(len(fids)):
                    icj = day_ic(Xt[:, j], yt, t_tr)
                    sgn = 1.0 if (icj == icj and icj >= 0) else -1.0
                    preds += sgn * te_X[:, j]
                preds /= len(fids)
            elif arm == "ic_blend":
                Xt, yt, t_tr = tr
                wj = np.zeros(len(fids))
                for j in range(len(fids)):
                    df = pd.DataFrame({"d": t_tr, "p": Xt[:, j], "y": yt})
                    ics = df.groupby("d").apply(
                        lambda g: g["p"].rank().corr(g["y"].rank()) if len(g) > 4 else np.nan,
                        include_groups=False).values
                    mu, sd = np.nanmean(ics), np.nanstd(ics, ddof=1)
                    wj[j] = mu / sd if sd and sd > 1e-12 else 0.0
                tot = np.abs(wj).sum() or 1.0
                preds = te_X @ (wj / tot)
            else:
                def objective(trial: "optuna.Trial") -> float:
                    params = space(arm, trial)
                    Xv = va[0]
                    pv, _ = fit_predict(arm, params, tr, va, Xv)
                    ic = day_ic(pv, va[1], va[2])
                    return ic if ic == ic else -1.0
                study = optuna.create_study(
                    direction="maximize",
                    sampler=optuna.samplers.TPESampler(seed=1000 + w))
                study.optimize(objective, n_trials=args.n_trials,
                               show_progress_bar=False)
                best_params = space(arm, study.best_trial)
                preds, n_iter = fit_predict(arm, best_params, tr, va, te_X)
                journal.append({"window": w, "test_start": str(dates[c].date()),
                                "params": study.best_params, "val_ic": study.best_value,
                                "n_iter": n_iter})
            oos[c:d][te_m] = preds
        return oos, journal

    def run_arm_nn(arm: str) -> tuple[np.ndarray, list[dict]]:
        """NN без Optuna: веса на train-100, эпохи по раннему стопу на val-30."""
        import torch
        from factor_portfolio.nn_combiner import _make_model, _sequences
        torch.set_num_threads(args.threads)
        oos = np.full((len(dates), len(secids)), np.nan, dtype=np.float64)
        journal = []
        for w, (a, b, c, d) in enumerate(windows):
            torch.manual_seed(1000 + w)
            m_tr = valid[a:b - skip]
            t_tr, s_tr = np.nonzero(m_tr)
            m_va = valid[b:c - skip]
            t_va, s_va = np.nonzero(m_va)
            if len(t_tr) < 200 or len(t_va) < 60:
                continue
            Xt = _sequences(cube, t_tr + a, s_tr, 20)
            yt = torch.from_numpy(y[a:b - skip][m_tr].astype(np.float32))
            Xv = _sequences(cube, t_va + b, s_va, 20)
            yv = torch.from_numpy(y[b:c - skip][m_va].astype(np.float32))
            model = _make_model(arm, len(fids))
            opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
            best, state, bad = float("inf"), None, 0
            for epoch in range(30):
                model.train()
                perm = torch.randperm(len(Xt))
                for lo in range(0, len(Xt), 512):
                    idx = perm[lo:lo + 512]
                    opt.zero_grad()
                    loss = ((model(Xt[idx]) - yt[idx]) ** 2).mean()
                    loss.backward()
                    opt.step()
                model.eval()
                with torch.no_grad():
                    vl = float(((model(Xv) - yv) ** 2).mean())
                if vl < best - 1e-9:
                    best, bad = vl, 0
                    state = {k: v.detach().clone() for k, v in model.state_dict().items()}
                else:
                    bad += 1
                    if bad >= 4:
                        break
            if state is not None:
                model.load_state_dict(state)
            model.eval()
            t_te, s_te = np.nonzero(np.ones((d - c, len(secids)), dtype=bool))
            Xe = _sequences(cube, t_te + c, s_te, 20)
            with torch.no_grad():
                preds = model(Xe).numpy().astype(np.float64)
            oos[c:d][:, :] = preds.reshape(d - c, len(secids))
            journal.append({"window": w, "test_start": str(dates[c].date()),
                            "epochs": epoch + 1, "val_mse": best})
        return oos, journal

    # --- карты по OOS-матрице ------------------------------------------------
    def cards(comp: "pd.DataFrame", tag: str) -> dict:
        out: dict = {}
        first = comp.dropna(how="all").index[0]
        for name, start, stop in (("full", max(first, pd.Timestamp(SIM_START)), None),
                                  ("val", GATE_START, GATE_END),
                                  ("test", TEST_START, None)):
            wf = run_walkforward(panel, comp, sim_start=start, sim_stop=stop,
                                 grid=FULL_GRID, price_basis="close")
            card_b1 = {k: float(v) for k, v in wf.metrics.items()}
            # Sharpe/Sortino сырые (правило 07-30): tz_metrics считает их над RUONIA
            r = wf.daily["ret"].dropna().values
            sd = r.std(ddof=1) if len(r) > 2 else 0.0
            card_b1["sharpe_ruonia_excess"] = card_b1.get("sharpe")
            card_b1["sharpe"] = (float(r.mean() / sd * np.sqrt(252))
                                 if sd > 1e-14 else float("nan"))
            dn = r[r < 0]
            sdn = dn.std(ddof=1) if len(dn) > 2 else 0.0
            card_b1["sortino"] = (float(r.mean() / sdn * np.sqrt(252))
                                  if sdn > 1e-14 else float("nan"))
            out[f"{name}_b1"] = card_b1
            wf.daily.to_csv(out_dir / f"daily_{tag}_{name}[close].csv")
            b2 = simulate_beta_neutral(comp, panel, sim_start=start, sim_stop=stop)
            out[f"{name}_b2"] = {k: float(v) for k, v in b2.metrics.items()}
            pd.DataFrame({"net": b2.net, "equity": (1 + b2.net).cumprod()}).to_csv(
                out_dir / f"daily_{tag}_{name}[B2].csv")
        return out

    for arm in arms:
        res_path = out_dir / f"{arm}.json"
        if res_path.is_file():
            print(f"{arm}: уже посчитан, пропуск")
            continue
        t0 = time.time()
        try:
            oos, journal = (run_arm_nn if arm in NN_ARMS else run_arm_ml)(arm)
            # вне вселенной (нет ни одного фактора на баре) прогноз не выдаётся
            comp = pd.DataFrame(np.where(feat_any, oos, np.nan),
                                index=dates, columns=secids)
            row = {"exp": args.exp, "arm": arm, "protocol":
                   f"wf {TRAIN_BARS}/{VAL_BARS}/{TEST_BARS} step {STEP}, "
                   f"optuna {0 if arm in NN_ARMS or arm in ('equal_rank', 'ic_blend') else args.n_trials}",
                   "fitness": meta.get("fitness"), "fitness_book": meta.get("fitness_book"),
                   "n_windows": len(windows),
                   "hp_journal": journal[:200],
                   **cards(comp, arm),
                   "seconds": round(time.time() - t0, 1)}
            res_path.write_text(json.dumps(row, indent=2, ensure_ascii=False,
                                           default=float))
            print(f"{arm}: full b1 pnl={row['full_b1']['net_pnl']:+.1%} "
                  f"val b1 pnl={row['val_b1']['net_pnl']:+.1%} "
                  f"test b1 pnl={row['test_b1']['net_pnl']:+.1%} "
                  f"({row['seconds']:.0f}с)")
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"{arm}: FAILED {type(exc).__name__}: {exc}")
    print(f"готово wf: exp_{args.exp} arms={arms}")


if __name__ == "__main__":
    main()
