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
      3 базисных пункта с оборота обеих сторон и БОЛЬШЕ НИЧЕГО (решение пользователя
      2026-07-29). Заём короткой ноги по RUONIA плюс спред и разница дивиденда в пользу
      кредитора из ряда убраны, поэтому конвенция возврата выручки от продажи в короткую
      больше ни на что не влияет и net_rebate равен net. Отклонение от приложения А.3
      постановки задачи осознанное.

Замер 2026-07-29, окно обучения, 60 факторов пула, медиана годовых ставок: валовой ряд
+0.47%, комиссия -6.09%, дивиденд -0.40%, заём -1.01% (оверлей) или -5.26% (против
депозита). Комиссия доминирует, потому что оборот книги 195-203 в год: веса решаются
заново каждый бар из полного вектора рангов, и торгуется вся разница. У книги B1 тормоз
встроен в механику (не более n_drop смен состава за бар), у B2 его нет вовсе, поэтому
книги различаются не только нейтрализацией. Отношение решает всё: книга зарабатывает
0.33 базисного пункта на единицу оборота и платит 3.0.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from foundation.annualization import ANNUAL_BARS
from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.market_series import market_return
from foundation.universe import liquid_mask
from factor_research.ic_metrics import shrunk_beta

CAP = float(os.environ.get("ALPHA_B2_CAP", "0.20"))            # потолок веса на имя
FEE = float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 1e4     # комиссия за сторону
MAX_PASSES = int(os.environ.get("ALPHA_B2_MAX_PASSES", "10"))
TOL = float(os.environ.get("ALPHA_B2_TOL", "1e-6"))
MIN_BETA_BARS = int(os.environ.get("ALPHA_B2_MIN_BETA_BARS", "125"))
# Состав книги: k имён с каждой стороны, за бар меняется не более n_drop с каждой.
# Та же механика, что у B1 (k=10, n_drop=1), поэтому книги различаются ровно одним:
# короткой ногой и нейтрализацией. Значения объявлены до прогонов и пишутся в паспорт.
TOP_K = int(os.environ.get("ALPHA_B2_TOPK", "10"))
N_DROP = int(os.environ.get("ALPHA_B2_NDROP", "1"))


@dataclass
class BetaNeutralResult:
    weights: pd.DataFrame
    net: pd.Series                 # консервативная конвенция (выручка от шорта не возвращается)
    net_rebate: pd.Series          # выручка возвращается и зарабатывает RUONIA
    realized_beta: float
    realized_beta_tstat: float
    unconverged_bars: int
    metrics: dict = field(default_factory=dict)
    turnover: pd.Series | None = None  # executed gross change per bar, against drifted weights


def shrink_beta(ret: pd.DataFrame, mkt: pd.Series, *,
                window: int = EVAL_PROTOCOL.beta_window_bars,
                min_periods: int = MIN_BETA_BARS) -> pd.DataFrame:
    """Шаг 0': та же оценка беты, что и у цели предсказания, с лагом в один бар.

    Тонкая обёртка над ic_metrics.shrunk_beta. Собственной реализации здесь больше нет:
    книга обязана гасить ровно ту бету, против которой оценивается фактор, иначе в
    резидуале цели остаётся рыночная часть, которую книга не хеджирует. Обрезка доходностей
    и сжатие Вашичека живут внутри общей функции.
    """
    return shrunk_beta(ret, mkt, window_bars=window, min_periods=min_periods).shift(1)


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


CAP_MODES = ("scale", "legacy")


def membership_weights(longs, shorts, beta_row: np.ndarray,
                       n_names: int, *, cap_mode: str = "scale",
                       cap=None) -> tuple[np.ndarray, bool, float]:
    """Веса ВНУТРИ выбранного состава: (веса, сошлось ли, доля выжившего сигнала).

    Состав уже отобран хвостами ранжирования, поэтому мнение выражается знаком: +1 у
    длинных, -1 у коротких. Дальше те же шаги 2-6 приложения А.3, что и у полного ранга.

    cap — потолок веса: None — CAP на каждую бумагу (путь до 08.10.2026 без изменений);
    массив длины n_names — свой потолок у каждой бумаги (лимит по обороту, 08.10.2026).
    В режиме scale книга уменьшается в max(|w_i| / cap_i) раз, если хоть один потолок нарушен.

    Доля выжившего сигнала это отношение нормы вектора после проекции к норме до неё.
    Величина нужна отдельным полем: книга нормируется на гросс 1 независимо от того,
    сколько мнения пережило нейтрализацию, поэтому фактор, который был в основном ставкой
    на бету, получает полный размер на шумовом остатке. Гросс мы не масштабируем, иначе
    факторы стали бы несопоставимы по риску, но доля записывается и попадает в отчёт.
    """
    idx = np.fromiter(sorted(set(longs) | set(shorts)), dtype=int)
    w = np.zeros(n_names, dtype=float)
    if idx.size < 4 or not np.isfinite(beta_row[idx]).all():
        return w, False, 0.0
    s = np.where(np.isin(idx, np.fromiter(longs, dtype=int, count=len(longs))), 1.0, -1.0)
    s = s - s.mean()
    n0 = float(np.linalg.norm(s))
    b = beta_row[idx]
    retention = float(np.linalg.norm(_project(s, b)) / n0) if n0 > 0 else 0.0

    # Порядок шагов: проекция, потолок, нормировка. Прежний порядок (проекция, нормировка,
    # потолок) зацикливался: нормировка на гросс 1 после обрезки поднимала веса обратно и
    # снова упиралась в потолок, поэтому 26% ребалансов не сходились за десять проходов. А
    # несошедшийся ребаланс означал, что состав книги уже обновлён, а веса нет, то есть
    # позиции переставали соответствовать составу. Теперь нормировка идёт последней, и
    # завершающая проекция ставит нейтральность точно; потолок при 20 именах и гроссе 1
    # (средний вес 0.05 против потолка 0.20) связывает редко, а его остаточное нарушение
    # записывается полем cap_violation.
    #
    # При 3 именах в ноге средний вес 1/6 = 0.167, и после завершающей проекции потолок
    # нарушался в 78% ребалансов (медиана наибольшего веса 0.216, максимум 0.31, замер
    # 29.09.2026 на случайном факторе 2013-2024). Режим cap_mode="scale" (по умолчанию)
    # после нормировки уменьшает всю книгу в 0.20 / max|w| раз, если потолок нарушен:
    # масштаб не трогает ни долларовую, ни бета-нейтральность, а гросс становится меньше
    # единицы. Так же потолок держит книга B2 эксперимента 44. Режим "legacy" оставляет
    # прежнее поведение для воспроизведения чисел до 29.09.2026.
    if cap_mode not in CAP_MODES:
        raise ValueError(f"cap_mode={cap_mode!r}: допустимы {CAP_MODES}")
    capv = CAP if cap is None else np.asarray(cap, dtype=float)[idx]
    x = s
    for _ in range(MAX_PASSES):
        x = _project(x, b)
        if np.abs(x).sum() < 1e-12:
            break
        capped = np.clip(x, -capv * np.abs(x).sum(), capv * np.abs(x).sum())
        if np.allclose(capped, x, atol=1e-15):
            break
        x = capped
    x = _project(x, b)
    gross = np.abs(x).sum()
    if gross < 1e-12:
        return w, False, retention
    x = x / gross
    if cap_mode == "scale":
        if cap is None:
            top = float(np.abs(x).max())
            if top > CAP:
                x = x * (CAP / top)
        else:
            top = float((np.abs(x) / capv).max())
            if top > 1.0:
                x = x / top
    ok = abs(float(b @ x)) < TOL and abs(float(x.sum())) < TOL
    w[idx] = x
    return w, ok, retention


def simulate_beta_neutral(factor: pd.DataFrame, panel: pd.DataFrame, *,
                          sim_start=None, sim_stop=None,
                          top_k: int = TOP_K, n_drop: int = N_DROP,
                          fee: float = FEE, cap_mode: str = "scale",
                          cost_mode: str | None = None) -> BetaNeutralResult:
    """Книга B2: хвосты top-k/bottom-k с drop-n, ребаланс только при смене состава.

    До 2026-07-29 книга решала веса заново КАЖДЫЙ бар из полного вектора центрированных
    рангов и торговала всю разницу. Оборот выходил 195-203 в год при гроссе 1.0, то есть
    каждый бар переставлялось 80% книги по модулю, и комиссия съедала валовой ряд в
    тринадцать раз. Замер на 40 факторах пула, окно обучения, годовые ставки:

        конструкция              оборот  валовой  комиссия  чистый  в плюсе  лучший
        полный ранг каждый бар    195    +0.79%    5.86%    -5.66%    10%    +4.85%
        хвосты 10/10 + drop-1      57    -0.75%    1.70%    -2.20%    25%    +8.84%
        хвосты 5/5  + drop-1      139    +0.05%    4.16%    -4.30%    10%    +4.30%

    Хвосты 5/5 проигрывают десятке: одно имя это 20% ноги против 10%, а состав верхней
    пятёрки нестабильнее, поэтому смена идёт почти каждый бар и оборот вырастает вдвое.
    У лучшего фактора пула при 10/10 годовой Sharpe 1.19 и +115% за окно обучения, то есть
    на спреде книга зарабатывает, когда оборот под контролем.

    Механика теперь та же, что у книги B1, и различие между книгами сведено к одному:
    короткая нога плюс нейтрализация. Держим k имён с каждой стороны, за бар меняем не
    более n_drop с каждой, веса пересчитываем ТОЛЬКО при смене состава, между сменами
    книга дрейфует вместе с ценами. Оборот считается против дрейфующей книги, а не против
    прошлой цели, поэтому комиссия не завышается движением цен.

    Лаг тот же, что у B1: решение принимается по закрытию бара t, сделка проходит по
    закрытию t+1, первая заработанная доходность приходится на t+2.
    """
    from foundation.costs import effective_fee
    fee = effective_fee(fee, cost_mode)
    ret = panel["ret"].unstack("secid")
    mkt = market_return(panel).reindex(ret.index).fillna(0.0)
    universe = liquid_mask(panel).reindex(index=ret.index, columns=ret.columns,
                                          fill_value=False)
    factor = factor.reindex(index=ret.index, columns=ret.columns).where(universe)
    beta = shrink_beta(ret, mkt).where(universe)

    f_a = factor.to_numpy(dtype=float)
    b_a = beta.to_numpy(dtype=float)
    r_a = np.nan_to_num(ret.to_numpy(dtype=float), nan=0.0)
    n_bars, n_names = ret.shape
    from foundation.splits import evaluation_mask
    active = evaluation_mask(panel).reindex(ret.index, fill_value=False).to_numpy()
    from foundation.trading_calendar import trading_mask, block_exits, metric_observations
    permitted = trading_mask(ret.index)
    exit_block = block_exits(active, ret.index)
    tradeable = ret.notna().to_numpy()
    if "value" in panel:
        tradeable &= panel.value.unstack("secid").reindex_like(ret).gt(0).to_numpy()
    # Счёт бара t торгуется на баре t+1: тот же сдвиг, что score_wide = factor.shift(1)
    # в книге B1. Первая заработанная доходность приходится на t+2.
    lag = max(EVAL_PROTOCOL.exec_lag_bars - 1, 1)

    held_l: set[int] = set()
    held_s: set[int] = set()
    cur = np.zeros(n_names, dtype=float)
    rows = np.zeros((n_bars, n_names), dtype=float)
    gross_path = np.zeros(n_bars)
    turn_path = np.zeros(n_bars)
    # Вклад каждой ноги отдельно. Книга держит гросс 0.5 в каждую сторону НАВЯЗАННО, а не
    # по измеренному спреду, поэтому фактор с односторонней альфой обязан взять ногу, у
    # которой мнения нет. Замер на пуле: длинная нога даёт +3.98% годовых сверх своей
    # рыночной части у 98% факторов, короткая -4.82% у 98%, то есть нижний дециль по этим
    # формулам на МосБирже обгонял рынок. Без разложения по ногам это неразличимо.
    long_path = np.zeros(n_bars)
    short_path = np.zeros(n_bars)
    gl_path = np.zeros(n_bars)
    gs_path = np.zeros(n_bars)
    retentions: list[float] = []
    unconverged = 0
    n_rebalances = 0
    cap_hit = 0
    scaled = 0
    purged = 0

    for i in range(n_bars):
        if not active[i]:
            continue
        if i:
            # дрейф: позиции едут вместе с ценами, капитал меняется на PnL книги
            w_long = np.where(cur > 0.0, cur, 0.0)
            w_short = np.where(cur < 0.0, cur, 0.0)
            long_path[i] = float((w_long * r_a[i]).sum())
            short_path[i] = float((w_short * r_a[i]).sum())
            gl_path[i] = float(w_long.sum())
            gs_path[i] = float(-w_short.sum())
            pnl = long_path[i] + short_path[i]
            gross_path[i] = pnl
            equity = 1.0 + pnl
            cur = (cur * (1.0 + r_a[i]) / equity) if abs(equity) > 1e-9 else cur

        if not permitted[i]:
            rows[i] = cur
            continue
        if exit_block[i]:
            if ((np.abs(cur) > 1e-12) & ~tradeable[i]).any():
                raise ValueError(f"cannot liquidate an untradeable position at reserved block boundary {ret.index[i]}")
            turn_path[i] = float(np.abs(cur).sum())
            cur = np.zeros(n_names)
            held_l.clear()
            held_s.clear()
            continue
        j = i - lag
        if j >= 0:
            s = f_a[j]
            live = np.isfinite(s) & np.isfinite(b_a[i])
            # Шаг 0 приложения А.3: имя остаётся в книге, только пока у него ЕСТЬ оценка
            # беты и оно живо во вселенной. Потеря оценки это принудительный выход, а не
            # повод пропустить ребаланс: раньше такой бар возвращал отказ, состав уже был
            # обновлён, а веса нет, и позиции переставали соответствовать составу (26%
            # ребалансов на пуле). Позиция без беты не может быть нейтрализована, поэтому
            # она закрывается.
            forced = [x for x in (held_l | held_s) if not np.isfinite(b_a[i][x])]
            if forced:
                held_l.difference_update(forced)
                held_s.difference_update(forced)
                purged += len(forced)
            cand = np.flatnonzero(live)
            if cand.size >= 2 * top_k + 2:
                order = cand[np.argsort(-s[cand])]
                top = set(order[:top_k].tolist())
                bot = set(order[-top_k:].tolist())
                # имя держим, пока оно не покинуло свой хвост; за бар выводим не более
                # n_drop с каждой стороны, худшее из выпавших первым
                out_l = sorted((x for x in held_l if x not in top), key=lambda x: s[x])[:n_drop]
                out_s = sorted((x for x in held_s if x not in bot), key=lambda x: -s[x])[:n_drop]
                held_l.difference_update(out_l)
                held_s.difference_update(out_s)
                before = (len(held_l), len(held_s))
                for x in order:
                    if len(held_l) >= top_k:
                        break
                    if x in top and x not in held_l and x not in held_s:
                        held_l.add(int(x))
                for x in order[::-1]:
                    if len(held_s) >= top_k:
                        break
                    if x in bot and x not in held_s and x not in held_l:
                        held_s.add(int(x))
                changed = (bool(out_l or out_s) or bool(forced)
                           or (len(held_l), len(held_s)) != before)
                if changed and held_l and held_s:
                    tgt, ok, retention = membership_weights(held_l, held_s, b_a[i], n_names,
                                                            cap_mode=cap_mode)
                    if np.abs(tgt).sum() > 1e-12:
                        # Ребаланс применяется всегда: состав уже обновлён, и пропуск
                        # перестановки оставил бы позиции не соответствующими составу.
                        # Шаг 6 приложения А.3 (бар помечается) реализован как СЧЁТЧИК:
                        # нейтральность проверяется постфактум шагом 7.
                        turn_path[i] = float(np.abs(tgt - cur).sum())
                        cur = tgt
                        retentions.append(retention)
                        n_rebalances += 1
                        cap_hit += int(np.abs(tgt).max() > CAP + 1e-9)
                        scaled += int(np.abs(tgt).sum() < 1.0 - 1e-9)
                    if not ok:
                        unconverged += 1
        rows[i] = cur

    weights = pd.DataFrame(rows, index=ret.index, columns=ret.columns)
    gross_ret = pd.Series(gross_path, index=ret.index)
    dw = pd.Series(turn_path, index=ret.index)
    leg = pd.DataFrame({"long": long_path, "short": short_path,
                        "gl": gl_path, "gs": gs_path}, index=ret.index)

    # Издержки книги это ТОЛЬКО комиссия 3 базисных пункта с каждой стороны (решение
    # пользователя 2026-07-29). Прежде поверх неё вычитались заём короткой ноги (RUONIA
    # плюс спред 2%) и разница дивиденда 0.13 в пользу кредитора; в конвенции против
    # депозита это давало 5.3% годовых, в конвенции оверлея 1.4%. Отклонение от
    # приложения А.3 постановки задачи осознанное и записано здесь.
    #
    # Побочный эффект правки важнее самой ставки: прежний заголовочный ряд net вычитал
    # RUONIA на короткий гросс, то есть был превышением над ставкой, тогда как net_pnl
    # книги B1 это полная доходность. Сравнение двух книг шло между разными величинами.
    # Теперь обе книги отчитываются полной доходностью за вычетом одной и той же комиссии.
    net = gross_ret - fee * dw
    net, dw, weights, leg = net.loc[active], dw.loc[active], weights.loc[active], leg.loc[active]
    net_rebate = net
    if sim_start is not None:
        keep = net.index >= pd.Timestamp(sim_start)
        net, net_rebate, dw = net[keep], net_rebate[keep], dw[keep]
        weights_w, leg = weights[keep], leg[keep]
    else:
        weights_w = weights
    if sim_stop is not None:
        keep = net.index <= pd.Timestamp(sim_stop)
        net, net_rebate, dw = net[keep], net_rebate[keep], dw[keep]
        weights_w, leg = weights_w.loc[net.index], leg.loc[net.index]

    # шаг 7: реализованная бета книги, проверка постфактум
    m = mkt.reindex(net.index).fillna(0.0)
    observed_net = metric_observations(net)
    realized_beta, tstat = _realized_beta(observed_net, m.reindex(observed_net.index))

    path = (1.0 + net).cumprod()
    peak = path.cummax().clip(lower=1.0)
    metrics = {
        "net_pnl": float(path.iloc[-1] - 1.0) if len(path) else 0.0,
        "max_drawdown": float((1.0 - path / peak).max()) if len(path) else 0.0,
        "sharpe": float(observed_net.mean() / observed_net.std(ddof=1) * np.sqrt(ANNUAL_BARS))
        if len(observed_net) > 2 and float(observed_net.std(ddof=1)) > 1e-12 else float("nan"),
        "net_pnl_rebate": float((1.0 + net_rebate).prod() - 1.0) if len(net_rebate) else 0.0,
        "gross_mean": float(weights_w.abs().sum(axis=1).mean()) if len(weights_w) else 0.0,
        "turnover_ann": float(dw.mean() * ANNUAL_BARS) if len(dw) else 0.0,
        "realized_beta": realized_beta,
        "realized_beta_tstat": tstat,
        "unconverged_bars": int(unconverged),
        "n_rebalances": float(n_rebalances),
        "cap_violation_frac": float(cap_hit / n_rebalances) if n_rebalances else 0.0,
        # доля ребалансов, где книга уменьшена ради потолка (cap_mode="scale")
        "cap_scaled_frac": float(scaled / n_rebalances) if n_rebalances else 0.0,
        "cap_scale": 1.0 if cap_mode == "scale" else 0.0,
        "forced_exits": float(purged),
        # доля мнения, пережившего нейтрализацию: см. membership_weights
        "signal_retention": float(np.mean(retentions)) if retentions else 0.0,
        "top_k": float(top_k), "n_drop": float(n_drop), "fee": float(fee),
        # Годовые ставки каждой ноги: сырая и за вычетом СВОЕЙ рыночной части (гросс ноги
        # умножить на доходность рынка). Односторонний фактор виден расхождением знаков.
        "long_ann": float(leg["long"].mean() * ANNUAL_BARS) if len(leg) else 0.0,
        "short_ann": float(leg["short"].mean() * ANNUAL_BARS) if len(leg) else 0.0,
        "long_excess_ann": float((leg["long"] - leg["gl"] * m).mean() * ANNUAL_BARS) if len(leg) else 0.0,
        "short_excess_ann": float((leg["short"] + leg["gs"] * m).mean() * ANNUAL_BARS) if len(leg) else 0.0,
    }
    return BetaNeutralResult(weights=weights, net=net, net_rebate=net_rebate,
                             realized_beta=realized_beta, realized_beta_tstat=tstat,
                             unconverged_bars=int(unconverged), metrics=metrics, turnover=dw)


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
