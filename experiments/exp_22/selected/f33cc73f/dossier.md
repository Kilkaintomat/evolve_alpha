# Фактор `f33cc73f` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Stable 126-day window for idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 2. Liquidity Anomaly: 5-day Corwin-Schultz spread proxy to penalize illiquid names
    # High spreads indicate microstructure friction and potential underperformance
    hl_ratio = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    cs_signal = RANK(EMA(hl_ratio, 5))

    # 3. Volume Trend: Institutional flow capture via 126-day baseline
    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))

    # 4. Volatility Scaling: Parkinson range dampener
    park = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = RANK(EMA(park, 60) / (EMA(park, 252) + 1e-9))

    # 5. Composite construction: Rank-based ensemble to ensure robustness
    # Averaging ranks reduces the impact of outliers and ensures independent contribution
    raw_signal = (trend_signal + vol_trend - cs_signal) / 3.0
    
    # Apply volatility dampener to focus on lower-variance, higher-quality signals
    final_signal = raw_signal / (vol_dampener + 0.5)

    # Final ranking for cross-sectional stability
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1345 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4129 | она же до штрафа за оборот |
| `rank_ic` | +0.0341 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3819 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3720 | RankICIR на окне допуска |
| `sharpe_val` | +0.8495 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2302 | Calmar там же |
| `mdd_val` | +0.2423 | максимальная просадка там же |
| `b2_sharpe` | +1.4066 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2549 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1784 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +111.3903 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8840 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`be08b9aa`; explore=`ad7dcd5f`; inspirations=`513bb5ac`, `8f0f07cf`

## Why this mutation
This mutation targets the turnover penalty by replacing the volatile raw-signal weights with a rank-based ensemble blend and extending smoothing windows. By incorporating a Corwin-Schultz liquidity spread and normalizing volatility, the mechanism improves idiosyncratic alpha stability while reducing microstructure-driven noise.

## Insights used
- [strategy_mutation] (beneficial) (high): Introduce a liquidity anomaly mechanism using the Corwin-Schultz spread proxy (high/low ratios over 5 days) to complement volume trends, as current volume-based signals are prone to high turnover.
- [policy_bias_optimization] (fragile) (medium): The current raw_signal weights (0.7 trend, 0.3 vol) are arbitrary. Use an optimization-agnostic blend by ranking components independently and averaging them to reduce the impact of outliers in raw data.

## Concrete changes from the parent
1. **Replaced arbitrary weights with a rank-based ensemble blend for all composite signals.** — Weighted sums of raw signals are sensitive to extreme outliers in specific input series. Ranking components individually before averaging ensures that each signal contributes equally to the cross-sectional order, preventing one skewed series from dominating the ensemble.
2. **Integrated a 5-day Corwin-Schultz liquidity spread proxy as a liquidity-risk penalty.** — The original model relied heavily on volatility and volume trends. Adding a microstructure-based liquidity proxy helps filter out names with rapidly vanishing market depth, which typically exhibit high turnover and poor risk-adjusted returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f33cc73f` | 26 | evolved | +3.1345 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `be08b9aa` | 8 | evolved | +2.2789 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `412d13d1` | 7 | evolved | +2.3360 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/be08b9aa.py
+++ child/f33cc73f.py
@@ -1,37 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, EMA, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack dataframes for cross-sectional operations
+    # Unstacking primitives
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Intraday pressure (Close vs VWAP)
-    # Captures liquidity-driven deviations; inverse sign exploits mean reversion
-    pressure = -(c - vwap) / (c + 1e-6)
+    # 1. Residual Momentum: Stable 126-day window for idiosyncratic alpha
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 2. Risk-adjusted Momentum: 20-day mean trend scaled by Parkinson Volatility
-    # Parkinson Range provides a robust proxy for intraday volatility
-    parkinson_vol = np.log(h / l).rolling(20).std()
-    trend = ret.rolling(20).mean() / (parkinson_vol + 1e-6)
+    # 2. Liquidity Anomaly: 5-day Corwin-Schultz spread proxy to penalize illiquid names
+    # High spreads indicate microstructure friction and potential underperformance
+    hl_ratio = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
+    cs_signal = RANK(EMA(hl_ratio, 5))
 
-    # 3. Market neutralization: isolate idiosyncratic alpha
-    # Subtract beta-residual to ensure market independence
-    beta = REGBETA(ret, mkt_ret, 250).shift(1)
-    residual_alpha = trend - (beta * mkt_ret)
+    # 3. Volume Trend: Institutional flow capture via 126-day baseline
+    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))
 
-    # 4. Composite signal creation
-    # Combine pressure and residual trend to diversify strategy alpha
-    raw_signal = RANK(residual_alpha) + RANK(pressure)
+    # 4. Volatility Scaling: Parkinson range dampener
+    park = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
+    vol_dampener = RANK(EMA(park, 60) / (EMA(park, 252) + 1e-9))
 
-    # 5. Decay and Smoothing: 5-day window to reduce turnover and increase responsiveness
-    # Faster decay window (5 days) addresses the high autocorrelation observed (0.989)
-    final_factor = DECAYLINEAR(raw_signal, 5)
+    # 5. Composite construction: Rank-based ensemble to ensure robustness
+    # Averaging ranks reduces the impact of outliers and ensures independent contribution
+    raw_signal = (trend_signal + vol_trend - cs_signal) / 3.0
+    
+    # Apply volatility dampener to focus on lower-variance, higher-quality signals
+    final_signal = raw_signal / (vol_dampener + 0.5)
 
-    return final_factor+    # Final ranking for cross-sectional stability
+    return RANK(final_signal)
```

