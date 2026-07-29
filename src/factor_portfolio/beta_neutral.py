"""Книга B2: бета-нейтральный длинно-короткий портфель (приложение А.3 отчёта об аудите).

Существующее наложение (factor_portfolio.backtest.run_long_short) долларово-нейтрально:
оно выполняет шаги 1, 2, 4 и 5 приложения и пропускает шаг 3, проекцию на бета-
нейтральность. Из-за этого его реализованная бета равна от -0.05 до -0.11: беты бумаг
различаются (медиана 0.81 при децилях 0.33 и 1.27), и долларовая нейтральность
бета-нейтральностью не является.

Здесь построение сделано целиком:

  0'. сжатие оценки беты к среднему по кросс-секции (Вашичек): ошибка нейтрализации
      пропорциональна ошибке беты, а оценка по 250 барам на сорока именах шумная;
  0.  имя входит в книгу, только если у него ЕСТЬ оценка беты; имя без оценки исключается,
      а не получает beta = 1, иначе неизвестная бета выдаётся за рыночную и тихо ломает
      нейтральность;
  1.  кросс-секционный ранг p = rank / (n + 1);
  2.  центрирование s = p - mean(p);
  3.  проекция на ортогональное дополнение к плоскости {1, beta}: сразу оба условия,
      1'w = 0 и beta'w = 0 (проекция только на бету портит долларовую нейтральность);
  4.  нормировка гросса: sum|w| = 1;
  5.  потолок 20% на имя (операция нелинейная и ломает шаги 3 и 4);
  6.  итерация 3-5 до |beta'w| < 1e-6 и |1'w| < 1e-6, не более 10 проходов; иначе бар
      помечается и книга на нём не перестраивается;
  7.  проверка постфактум: реализованная бета книги измеряется регрессией её дневной
      доходности на рыночную и должна быть статистически неотличима от нуля;
  8.  исполнение и издержки: решение по закрытию t, исполнение по закрытию t+1, комиссия
      3 базисных пункта с оборота обеих сторон, короткая позиция платит RUONIA плюс спред
      2% годовых на свою рыночную стоимость и полный дивиденд кредитору. Результат
      приводится в двух конвенциях возврата выручки от продажи в короткую: разница между
      ними превышала единицу по Sharpe, поэтому решение принимается по консервативной.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.market_series import market_return
from foundation.universe import liquid_mask
from factor_portfolio import ls_frictions as fr
from factor_research.ic_metrics import rolling_beta

CAP = float(os.environ.get("ALPHA_B2_CAP", "0.20"))            # потолок веса на имя
FEE = float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 1e4     # комиссия за сторону
MAX_PASSES = int(os.environ.get("ALPHA_B2_MAX_PASSES", "10"))
TOL = float(os.environ.get("ALPHA_B2_TOL", "1e-6"))
MIN_BETA_BARS = int(os.environ.get("ALPHA_B2_MIN_BETA_BARS", "125"))


@dataclass
class BetaNeutralResult:
    weights: pd.DataFrame
    net: pd.Series                 # консервативная конвенция (выручка от шорта не возвращается)
    net_rebate: pd.Series          # выручка возвращается и зарабатывает RUONIA
    realized_beta: float
    realized_beta_tstat: float
    unconverged_bars: int
    metrics: dict = field(default_factory=dict)


def shrink_beta(ret: pd.DataFrame, mkt: pd.Series, *,
                window: int = EVAL_PROTOCOL.beta_window_bars,
                min_periods: int = MIN_BETA_BARS) -> pd.DataFrame:
    """Шаг 0': оценка беты по 250 барам со сжатием к среднему по кросс-секции (Вашичек).

    Вес оценки w_i = sigma2_cs / (sigma2_cs + sigma2_i), где sigma2_i выборочная дисперсия
    самой оценки для имени i, а sigma2_cs дисперсия оценок по кросс-секции. Чем шумнее
    оценка отдельного имени, тем сильнее она притягивается к среднему.

    Бета применяется с лагом в один бар (как в резидуализации), поэтому в момент решения
    она уже известна.
    """
    mkt = mkt.reindex(ret.index).fillna(0.0)
    var_m = mkt.rolling(window, min_periods=min_periods).var()
    # Бета по общим барам: у имени с пропуском ковариация и дисперсия иначе считались бы по
    # разным подвыборкам и оценка смещалась бы на (n_рынок - 1) / (n_общих - 1).
    beta_hat = rolling_beta(ret, mkt, window, min_periods)

    # Дисперсия оценки МНК: sigma2_resid / (T * var(mkt)). Остаточную дисперсию берём как
    # var(ret) * (1 - rho^2) на том же окне.
    var_r = ret.rolling(window, min_periods=min_periods).var()
    corr = ret.rolling(window, min_periods=min_periods).corr(mkt)
    resid_var = var_r * (1.0 - corr.pow(2)).clip(lower=0.0)
    var_beta = resid_var.div((var_m * float(window)).where(var_m > 0), axis=0)

    mean_cs = beta_hat.mean(axis=1)
    var_cs = beta_hat.var(axis=1)
    w = var_cs.to_numpy()[:, None] / (var_cs.to_numpy()[:, None] + var_beta.to_numpy())
    w = np.clip(np.nan_to_num(w, nan=0.0), 0.0, 1.0)
    shrunk = w * beta_hat.to_numpy() + (1.0 - w) * mean_cs.to_numpy()[:, None]
    out = pd.DataFrame(shrunk, index=ret.index, columns=ret.columns)
    return out.where(beta_hat.notna()).shift(1)


def _project(s: np.ndarray, beta: np.ndarray) -> np.ndarray:
    """Шаг 3: проекция на ортогональное дополнение к плоскости {1, beta}."""
    A = np.column_stack([np.ones_like(beta), beta])
    gram = A.T @ A
    if abs(np.linalg.det(gram)) < 1e-12:
        # вырождение возможно только когда все беты равны; тогда достаточно центрирования
        return s - s.mean()
    return s - A @ np.linalg.solve(gram, A.T @ s)


def target_weights(factor_row: np.ndarray, beta_row: np.ndarray) -> tuple[np.ndarray, bool]:
    """Шаги 1-6 для одного бара: (веса, сошлось ли)."""
    live = np.isfinite(factor_row) & np.isfinite(beta_row)
    w = np.zeros_like(factor_row, dtype=float)
    n = int(live.sum())
    if n < 4:
        return w, True
    f = factor_row[live]
    beta = beta_row[live]

    order = np.argsort(np.argsort(f))          # ранг 0..n-1
    p = (order + 1.0) / (n + 1.0)              # шаг 1
    s = p - p.mean()                           # шаг 2

    x = s
    ok = False
    for _ in range(MAX_PASSES):
        x = _project(x, beta)                  # шаг 3
        gross = np.abs(x).sum()
        if gross < 1e-12:
            break
        x = x / gross                          # шаг 4
        capped = np.clip(x, -CAP, CAP)         # шаг 5
        if (abs(float(beta @ capped)) < TOL and abs(float(capped.sum())) < TOL
                and np.allclose(capped, x, atol=1e-12)):
            x = capped
            ok = True
            break
        x = capped
    else:
        ok = (abs(float(beta @ x)) < TOL and abs(float(x.sum())) < TOL)
    if not ok:
        ok = (abs(float(beta @ x)) < TOL and abs(float(x.sum())) < TOL)
    w[live] = x
    return w, ok


def simulate_beta_neutral(factor: pd.DataFrame, panel: pd.DataFrame, *,
                          sim_start=None, sim_stop=None,
                          borrow_spread: float = fr.BORROW_SPREAD) -> BetaNeutralResult:
    """Книга B2 по приложению А.3, обе конвенции возврата выручки от шорта."""
    ret = panel["ret"].unstack("secid")
    mkt = market_return(panel).reindex(ret.index).fillna(0.0)
    universe = liquid_mask(panel).reindex(index=ret.index, columns=ret.columns,
                                          fill_value=False)
    factor = factor.reindex(index=ret.index, columns=ret.columns).where(universe)
    beta = shrink_beta(ret, mkt).where(universe)

    rows, unconverged = [], 0
    f_a, b_a = factor.to_numpy(dtype=float), beta.to_numpy(dtype=float)
    for i in range(len(ret.index)):
        w, ok = target_weights(f_a[i], b_a[i])
        if not ok:
            # шаг 6: бар помечается, книга на нём не перестраивается
            unconverged += 1
            w = rows[-1] if rows else np.zeros(ret.shape[1])
        rows.append(w)
    weights = pd.DataFrame(rows, index=ret.index, columns=ret.columns)

    # шаг 8: решение по закрытию t исполняется по закрытию t+1, первая заработанная
    # доходность приходится на t+2 (та же дисциплина, что у книги B1)
    exec_w = weights.shift(EVAL_PROTOCOL.exec_lag_bars).fillna(0.0)
    gross_ret = (exec_w * ret.fillna(0.0)).sum(axis=1)
    dw = (exec_w - exec_w.shift(1).fillna(0.0)).abs().sum(axis=1)
    fees = FEE * dw
    div_pen = fr.short_div_penalty(exec_w, panel).reindex(gross_ret.index).fillna(0.0)
    carry_full = fr.short_carry_cost(exec_w, panel, borrow_spread=borrow_spread,
                                     rebate_proceeds=False).reindex(gross_ret.index).fillna(0.0)
    carry_rebate = fr.short_carry_cost(exec_w, panel, borrow_spread=borrow_spread,
                                       rebate_proceeds=True).reindex(gross_ret.index).fillna(0.0)

    net = gross_ret - fees - div_pen - carry_full
    net_rebate = gross_ret - fees - div_pen - carry_rebate
    if sim_start is not None:
        keep = net.index >= pd.Timestamp(sim_start)
        net, net_rebate, exec_w = net[keep], net_rebate[keep], exec_w[keep]
    if sim_stop is not None:
        keep = net.index <= pd.Timestamp(sim_stop)
        net, net_rebate, exec_w = net[keep], net_rebate[keep], exec_w[keep]

    # шаг 7: реализованная бета книги, проверка постфактум
    m = mkt.reindex(net.index).fillna(0.0)
    realized_beta, tstat = _realized_beta(net, m)

    path = (1.0 + net).cumprod()
    peak = path.cummax()
    metrics = {
        "net_pnl": float(path.iloc[-1] - 1.0) if len(path) else 0.0,
        "max_drawdown": float((1.0 - path / peak).max()) if len(path) else 0.0,
        "sharpe": float(net.mean() / net.std(ddof=1) * np.sqrt(252.0))
        if len(net) > 2 and float(net.std(ddof=1)) > 1e-12 else float("nan"),
        "net_pnl_rebate": float((1.0 + net_rebate).prod() - 1.0) if len(net_rebate) else 0.0,
        "gross_mean": float(exec_w.abs().sum(axis=1).mean()) if len(exec_w) else 0.0,
        "turnover_ann": float(dw.reindex(net.index).mean() * 252.0) if len(net) else 0.0,
        "realized_beta": realized_beta,
        "realized_beta_tstat": tstat,
        "unconverged_bars": int(unconverged),
    }
    return BetaNeutralResult(weights=weights, net=net, net_rebate=net_rebate,
                             realized_beta=realized_beta, realized_beta_tstat=tstat,
                             unconverged_bars=int(unconverged), metrics=metrics)


def _realized_beta(net: pd.Series, mkt: pd.Series) -> tuple[float, float]:
    """Шаг 7: регрессия дневной доходности книги на рыночную, бета и её t-статистика."""
    x = mkt.to_numpy(dtype=float)
    y = net.to_numpy(dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 30 or float(np.var(x)) <= 0:
        return float("nan"), float("nan")
    x_c = x - x.mean()
    beta = float((x_c @ (y - y.mean())) / (x_c @ x_c))
    resid = y - y.mean() - beta * x_c
    se = float(np.sqrt(resid.var(ddof=2) / (x_c @ x_c))) if len(x) > 2 else float("nan")
    return beta, (beta / se if se and np.isfinite(se) and se > 0 else float("nan"))
