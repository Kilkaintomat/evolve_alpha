# Фактор `3e3d0a24` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use faster EMA(10) to detect intraday friction shifts
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Reduced windows (10, 30) to increase signal agility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 30) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 30-day window for faster response
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 30) / (TS_STD(res_ret, 30) + 1e-9))

    # 4. Lottery Effect Penalty: 20-day lookback for stability
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 5. Overnigh & Intraday micro-structure
    # Split capture of overnight gap and intraday reversal
    gap = (o / c_prev) - 1.0
    intraday = (o - c) / c_prev
    rel_vol = vol / TS_MEAN(vol, 30).replace(0, 1e-9)
    micro_signal = RANK(EMA(gap, 5) * rel_vol) + RANK(EMA(intraday, 5))

    # 6. Composite construction: Milder logarithmic dampener for high-vol regimes
    scale = 1.0 / (1.0 + np.log(1.0 + vol_term_struct))
    raw_signal = (0.35 * trend_signal + 0.3 * micro_signal - 0.2 * cs_spread - 0.15 * lottery_penalty) * scale

    # 7. Final ranking: Rank the combined composite factor
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4112 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7343 | она же до штрафа за оборот |
| `rank_ic` | +0.0273 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4667 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0024 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2872 | RankICIR на окне допуска |
| `sharpe_val` | +1.2621 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6614 | Calmar там же |
| `mdd_val` | +0.2591 | максимальная просадка там же |
| `b2_sharpe` | +1.3521 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2062 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0915 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +129.2169 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7735 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`87ae893c`; explore=`8b47d55f`; inspirations=`c13bf00c`, `17174cdf`

## Why this mutation
Increased signal agility by shortening EMA windows to reduce autocorrelation and turnover drag, while introducing a liquidity-weighted intraday reversal to capture microstructure inefficiencies. The integration of a non-linear volatility dampener replaces an overly aggressive term structure, improving overall risk-adjusted performance.

## Insights used
- Factor is overly stable (autocorr 0.994), incurring low turnover but missing fast-moving alpha. Reduce EMA smoothing windows (currently 20-60) to increase signal agility and improve RankICIR recency.
- The 'scale = 1.0 / (vol_term_struct + 1e-9)' component is intended to dampen high-vol, but the scaling is too aggressive, leading to unstable signal ranking. Replace with a milder log-based dampener.
- Intraday reversal (o-c) is only one component. Introduce overnight gap (c_prev - o) to capture separate microstructure effects, which are distinct from the current intraday pressure signal.

## Concrete changes from the parent
1. **Reduced smoothing windows from (20, 60) to (10, 30) for trend and volatility components.** — High autocorrelation (0.994) indicated the signal was too slow; shorter windows improve responsiveness to regime shifts without excessive noise increase.
2. **Replaced linear inverse volatility scaling (1/x) with a logarithmic dampener (1 / (1 + log(1 + vol_struct))).** — Original scaling was too punitive during market volatility spikes, leading to ranking instability; logarithmic decay provides a smoother, more robust dampener.
3. **Added an overnight gap component (c_prev - o) scaled by relative volume.** — Separating overnight information from intraday reversal captures distinct micro-structural frictions, diversifying alpha sources and reducing reliance on a single mechanism.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3e3d0a24` | 19 | evolved | +2.4112 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `87ae893c` | 18 | evolved | +3.7211 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/87ae893c.py
+++ child/3e3d0a24.py
@@ -4,7 +4,7 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack data for cross-sectional processing; unstacking is necessary for cross-sectional rank operations
+    # Unpack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -12,39 +12,37 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    c_prev = c.shift(1)
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Measures daily price range as an indicator of information-driven friction
+    # Use faster EMA(10) to detect intraday friction shifts
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 10))
 
     # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Measures regime-specific volatility to filter out momentum in high-volatility environments
+    # Reduced windows (10, 30) to increase signal agility
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_term_struct = EMA(park, 10) / (EMA(park, 30) + 1e-9)
 
-    # 3. Residual Trend Component: Use EMA to capture persistent drift, neutral to market beta
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Trend Component
+    # Beta-neutralized trend with 30-day window for faster response
+    beta = REGBETA(ret, mkt_ret, 30).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 30) / (TS_STD(res_ret, 30) + 1e-9))
 
-    # 4. Intraday Reversal: Captures overnight sentiment pressure
-    # Exploits reversal of overnight gap relative to daily trend
-    intraday_rev = RANK((o - c) / c.shift(1))
+    # 4. Lottery Effect Penalty: 20-day lookback for stability
+    lottery_penalty = RANK(TS_MAX(ret, 20))
 
-    # 5. Lottery-Effect Penalty: Relative range to volatility
-    # Targets lottery-prone stocks by measuring spikes relative to local volatility regimes
-    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 60) + 1e-9))
+    # 5. Overnigh & Intraday micro-structure
+    # Split capture of overnight gap and intraday reversal
+    gap = (o / c_prev) - 1.0
+    intraday = (o - c) / c_prev
+    rel_vol = vol / TS_MEAN(vol, 30).replace(0, 1e-9)
+    micro_signal = RANK(EMA(gap, 5) * rel_vol) + RANK(EMA(intraday, 5))
 
-    # 6. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
+    # 6. Composite construction: Milder logarithmic dampener for high-vol regimes
+    scale = 1.0 / (1.0 + np.log(1.0 + vol_term_struct))
+    raw_signal = (0.35 * trend_signal + 0.3 * micro_signal - 0.2 * cs_spread - 0.15 * lottery_penalty) * scale
 
-    # 7. Composite construction: combine signals with volatility scaling
-    # Weights adjusted to integrate new intraday signals and volatility-normalized lottery penalties
-    raw_signal = (0.4 * trend_signal + 0.2 * intraday_rev - 0.2 * cs_spread - 0.1 * amihud_divergence - 0.1 * lottery_penalty)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
-
-    # 8. Smoothing: Reduced EMA window to 20 to increase agility and responsiveness
-    # This balances persistence with information retention and turnover costs
-    return RANK(EMA(scaled_signal, 20))+    # 7. Final ranking: Rank the combined composite factor
+    return RANK(raw_signal)
```

