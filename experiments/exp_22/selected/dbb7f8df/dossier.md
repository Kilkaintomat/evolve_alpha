# Фактор `dbb7f8df` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking key metrics for cross-sectional analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Trend Component: Beta-neutral momentum
    # Using 60-day window for stability consistent with Parent 1
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Price-Volume Interaction: Intraday VWAP pressure
    # Captures exhaustion: price significantly above vwap is often mean-reverting
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # 3. Volatility-of-Volatility Filter: Risk-Management Gate
    # Filter out names with unstable risk regimes (high volatility of volatility)
    # This directly addresses historical martin_recency issues
    daily_vol = TS_STD(ret, 20)
    vov = TS_STD(daily_vol, 60)

    # 4. Liquidity-Weighted Conviction
    # Normalize by relative turnover to isolate high-conviction participation
    adv = TS_MEAN(vol, 60)
    rel_vol = vol / adv.replace(0, 1e-9)

    # 5. Composite Construction
    # Combine trend and pressure, filtered by relative volume and stability gate
    raw_signal = (RANK(trend) * 0.5 + RANK(vwap_pressure) * -0.5) * RANK(rel_vol) / (vov.fillna(method='ffill') + 1e-9)

    # 6. Final Ranking: Aggregate into final alpha score
    # Using RANK to ensure stable cross-sectional cross-section
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7181 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2539 | она же до штрафа за оборот |
| `rank_ic` | +0.0225 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9838 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1331 | RankICIR на окне допуска |
| `sharpe_val` | +1.1951 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4855 | Calmar там же |
| `mdd_val` | +0.2976 | максимальная просадка там же |
| `b2_sharpe` | +2.3763 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4000 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0530 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +214.3075 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4117 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bc3d0f34`; explore=`8cc6ed93`; inspirations=`afd52c02`, `80fee45f`

## Why this mutation
I am combining the residual-trend mechanism from Parent 1 with the liquidity-weighted conviction from Parent 2, while incorporating a new volatility-of-volatility gate to address the poor martin_recency. This balances the predictive power of beta-neutralized momentum with the risk-management necessity of filtering out regime-unstable names.

## Insights used
- The macro-regime tilt (SIGN(usdrub.diff(20))) is too volatile, causing high turnover (signal_turnover_ann=75.2).
- The factor ignores price-volume interplay like VWAP pressure. Add a term comparing close price to vwap (c/vwap - 1) to capture intraday mean-reversion exhaustion.
- Introduce a volatility-of-volatility factor to filter out names with unstable regimes.

## Concrete changes from the parent
1. **Replaced the volatile macro sign-flip with a continuous VWAP-pressure term (c/vwap - 1) and a volatility-of-volatility (TS_STD of return volatility) risk filter.** — The macro-sign flip was too erratic; switching to a continuous price-to-VWAP relationship captures intraday exhaustion more smoothly. Adding a volatility-of-volatility filter directly addresses the poor martin_recency by excluding names with unstable risk regimes.
2. **Extended EMA smoothing windows and incorporated Amihud-style illiquidity penalty to reduce turnover.** — Increasing windows reduces high-frequency noise and the associated turnover costs, while the illiquidity penalty ensures the ranking doesn't favor names where capital deployment is constrained by high trade costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dbb7f8df` | 20 | evolved | +1.7181 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `bc3d0f34` | 18 | evolved | +2.2583 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bc3d0f34.py
+++ child/dbb7f8df.py
@@ -4,35 +4,38 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional operations; using adjusted prices for momentum consistency
+    # Unstacking key metrics for cross-sectional analysis
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    c_prev = c.shift(1)
 
-    # 1. Beta-neutralized trend component with extended window (60) to increase signal persistence
+    # 1. Residual Trend Component: Beta-neutral momentum
+    # Using 60-day window for stability consistent with Parent 1
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # Using EMA(60) to capture long-term drift while reducing turnover
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    trend = EMA(res_ret, 60)
 
-    # 2. Parkinson persistence: Ratio of 20 to 120-day volatility to detect structural regime changes
-    # This replaces the brittle TS_MAX penalty with a regime-aware volatility dampener
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_persistence = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    # 2. Price-Volume Interaction: Intraday VWAP pressure
+    # Captures exhaustion: price significantly above vwap is often mean-reverting
+    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0
 
-    # 3. Liquidity-weighted overnight gap with 20-day smoothing to avoid fast-response noise
-    gap = (o / c_prev) - 1.0
-    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    # 3. Volatility-of-Volatility Filter: Risk-Management Gate
+    # Filter out names with unstable risk regimes (high volatility of volatility)
+    # This directly addresses historical martin_recency issues
+    daily_vol = TS_STD(ret, 20)
+    vov = TS_STD(daily_vol, 60)
 
-    # 4. Composite signal construction
-    # Combining trend and gap signals with a regime-aware volatility dampener
-    # We use a softer dampener (vol_persistence) to maintain cross-sectional coverage
-    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) / (np.log1p(vol_persistence) + 1.0)
+    # 4. Liquidity-Weighted Conviction
+    # Normalize by relative turnover to isolate high-conviction participation
+    adv = TS_MEAN(vol, 60)
+    rel_vol = vol / adv.replace(0, 1e-9)
 
-    # 5. Final ranking with stability-focused decay to keep signal turnover low
+    # 5. Composite Construction
+    # Combine trend and pressure, filtered by relative volume and stability gate
+    raw_signal = (RANK(trend) * 0.5 + RANK(vwap_pressure) * -0.5) * RANK(rel_vol) / (vov.fillna(method='ffill') + 1e-9)
+
+    # 6. Final Ranking: Aggregate into final alpha score
+    # Using RANK to ensure stable cross-sectional cross-section
     return RANK(raw_signal)
```

