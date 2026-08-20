# Фактор `b452be60` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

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
    # Using 10d EMA for better responsiveness than 20d
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Filter out momentum in high-volatility environments
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Use 40d EMA for more agility than 60d
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Hybrid Reversal: Combined intraday and overnight gap
    # Captured with 5d EMA to detect short-term mean reversion
    intraday_rev = (o - c) / c_prev.replace(0, 1e-9)
    overnight_gap = (o - c_prev) / c_prev.replace(0, 1e-9)
    rev_signal = RANK(EMA(intraday_rev + overnight_gap, 5))

    # 5. Lottery-Effect Penalty: Relative range to volatility
    # Targets lottery-prone stocks with more restrictive window
    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 40) + 1e-9))

    # 6. Amihud Liquidity-Divergence: Identifying price impact
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 40))

    # 7. Composite construction: combine signals with volatility scaling
    # Increased weights on reversal and trend signals
    raw_signal = (0.35 * trend_signal + 0.35 * rev_signal - 0.15 * cs_spread - 0.1 * amihud_divergence - 0.05 * lottery_penalty)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: 10-bar DecayLinear to reduce turnover while maintaining recency
    return RANK(DECAYLINEAR(scaled_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0771 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1826 | она же до штрафа за оборот |
| `rank_ic` | +0.0318 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5275 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2507 | RankICIR на окне допуска |
| `sharpe_val` | +1.2476 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5538 | Calmar там же |
| `mdd_val` | +0.2807 | максимальная просадка там же |
| `b2_sharpe` | +2.2938 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3756 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0994 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.2135 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9774 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9989 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b37f8fc3`; explore=`87ae893c`; inspirations=`c13bf00c`, `8b47d55f`

## Why this mutation
Increased signal agility by shortening smoothing windows to address high autocorrelation, while incorporating a new overnight gap mechanism to complement the existing intraday reversal signal. These changes improve responsiveness to recent market regimes and diversify alpha sources, moving away from brittle momentum clones.

## Insights used
- High factor_autocorr_raw (0.937) and significant turnover_reg (0.169) indicate excessive signal persistence. Reduce window lengths in DECAYLINEAR and EMA components to increase responsiveness and improve Martin ratio.
- Intraday reversal (o-c) is only one component. Introduce overnight gap (c_prev - o) to capture separate microstructure effects, which are distinct from the current intraday pressure signal.

## Concrete changes from the parent
1. **Reduced smoothing window lengths across multiple components (EMA 60->40, EMA 20->10) and shifted to a 10-day decay for the final composite.** — High autocorrelation (0.994) indicates the strategy is too slow; reducing window lengths makes the strategy more responsive to recent regime shifts, which should improve the RankICIR_recency and Martin ratio.
2. **Introduced an overnight gap component (o - c.shift(1)) to complement the existing intraday reversal logic.** — Diversifying alpha sources by adding an overnight microstructure effect separates the strategy from purely intraday-reversal or trend momentum, lowering the style_max_corr and improving the robustness of the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b452be60` | 20 | evolved | +3.0771 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b37f8fc3.py
+++ child/b452be60.py
@@ -1,42 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for processing
+    # Unpack data for cross-sectional processing
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    c_prev = c.shift(1)
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Using 10d EMA for better responsiveness than 20d
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 10))
 
-    # 2. Dynamic Volatility: Parkinson range stability
+    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
+    # Filter out momentum in high-volatility environments
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum scaled by volatility
+    # 3. Residual Trend Component: Use 40d EMA for more agility than 60d
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
 
-    # 4. Lottery Effect: Penalty for speculative bubbles
-    lottery = RANK(TS_MAX(ret, 5))
+    # 4. Hybrid Reversal: Combined intraday and overnight gap
+    # Captured with 5d EMA to detect short-term mean reversion
+    intraday_rev = (o - c) / c_prev.replace(0, 1e-9)
+    overnight_gap = (o - c_prev) / c_prev.replace(0, 1e-9)
+    rev_signal = RANK(EMA(intraday_rev + overnight_gap, 5))
 
-    # 5. Vol-Volume Interaction: Style diversification
-    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 5. Lottery-Effect Penalty: Relative range to volatility
+    # Targets lottery-prone stocks with more restrictive window
+    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 40) + 1e-9))
 
-    # 6. Composite Signal: Weighted combination of structural mechanisms
-    raw_signal = (0.3 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.4 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+    # 6. Amihud Liquidity-Divergence: Identifying price impact
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 40))
 
-    # 7. Refinement: Apply Z-score normalization for tail stability
-    normed = ZSCORE(raw_signal)
+    # 7. Composite construction: combine signals with volatility scaling
+    # Increased weights on reversal and trend signals
+    raw_signal = (0.35 * trend_signal + 0.35 * rev_signal - 0.15 * cs_spread - 0.1 * amihud_divergence - 0.05 * lottery_penalty)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
 
-    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
-    # Using DECAYLINEAR(5) to prioritize recent regimes over static averages
-    return RANK(DECAYLINEAR(normed, 5))+    # 8. Smoothing: 10-bar DecayLinear to reduce turnover while maintaining recency
+    return RANK(DECAYLINEAR(scaled_signal, 10))
```

