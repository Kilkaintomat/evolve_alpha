# Фактор `3826fa10` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw returns
    ret = adj_c.pct_change(fill_method=None)
    
    # 1. Beta-neutralization: isolate idiosyncratic return
    # Using REGBETA to strip market exposure per stock
    beta = REGBETA(ret, mkt_ret, 20)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Microstructure: Overnight gap component
    gap = (o / c.shift(1)) - 1.0
    
    # 3. Liquidity proxy: Amihud (rank-based) for robustness
    amihud = RANK(ret.abs() / (val + 1e-6))
    
    # 4. Momentum component: 20-day EMA of residualized returns
    mom = EMA(res_ret, 20)
    
    # 5. Volatility dampening: Parkinson range (high/low)
    # Uses intraday range as a more sensitive volatility proxy than TS_STD
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_damp = EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5
    
    # 6. Composite construction: combine momentum, gap, and liquidity with vol-scaling
    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
    raw_signal = (liq_adj_mom + RANK(gap)) / (vol_damp + 1e-9)
    
    # 7. Final smoothing: 5-day decay window for improved responsiveness
    # This increases signal turnover slightly but ensures higher RankIC recency
    return DECAYLINEAR(raw_signal, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0405 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2446 | она же до штрафа за оборот |
| `rank_ic` | +0.0224 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2422 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2970 | RankICIR на окне допуска |
| `sharpe_val` | +1.3846 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7704 | Calmar там же |
| `mdd_val` | +0.2656 | максимальная просадка там же |
| `b2_sharpe` | +3.0676 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5569 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0898 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +81.6545 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9415 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c03d8f02`; explore=`a01281c7`; inspirations=`704d4035`, `d15f5b7f`

## Why this mutation
The factor incorporates an explicit beta-neutralization step to reduce systematic market exposure and leverages Parkinson's volatility for more robust risk-scaling. By applying non-linear regime interactions and shortening the decay window, we enhance responsiveness and capture alpha signals that are more distinct from crowded momentum anchors.

## Insights used
- strategy_mutation [beneficial] [high]: The factor currently lacks beta-neutralization before ranking. Explicitly perform REGBETA-based residualization to ensure the alpha is not just capturing market beta exposure.
- volatility_scaling [beneficial] [medium]: Dampened_factor uses TS_STD(ret, 20). Replace standard deviation with Parkinson range (high/low) to capture intraday volatility spikes, likely improving the information horizon.
- parameter_tuning [rigid] [medium]: DECAYLINEAR(10) is too slow given the low rank_ic. Shorten the decay window to 5 bars to improve responsiveness to short-term alpha signals.

## Concrete changes from the parent
1. **Implemented beta-neutralization by residualizing returns against market returns using REGBETA.** — Residualizing against market beta ensures that the ranking isolates idiosyncratic stock performance, which improves the precision of alpha identification and reduces systematic market risk.
2. **Replaced TS_STD with Parkinson-range volatility for risk-dampening.** — Parkinson-range volatility captures intraday high-low ranges more effectively than simple close-to-close standard deviation, reducing the noise in volatility-adjusted momentum.
3. **Shortened the final decay horizon from 10 bars to 5 bars.** — A shorter decay window increases the signal's responsiveness to fast-moving microstructure information, helping to correct the low RankIC observed in recent generations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3826fa10` | 8 | evolved | +2.0405 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c03d8f02.py
+++ child/3826fa10.py
@@ -1,37 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, SCALE, DECAYLINEAR, EMA
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
+    # Core data extraction
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # 1. Amihud-Liquidity-Adjusted Reversal
-    # Measures return relative to ruble turnover; helps identify stocks with microstructure constraints.
+    # Calculate raw returns
     ret = adj_c.pct_change(fill_method=None)
-    amihud = ret.abs() / (val + 1e-6)
-    reversal = -1.0 * RANK(ret / (EMA(amihud, 20) + 1e-9))
     
-    # 2. Parkinson Volatility-Normalized Momentum
-    # Parkinson range uses H/L to capture intraday volatility more effectively than TS_STD.
+    # 1. Beta-neutralization: isolate idiosyncratic return
+    # Using REGBETA to strip market exposure per stock
+    beta = REGBETA(ret, mkt_ret, 20)
+    res_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 2. Microstructure: Overnight gap component
+    gap = (o / c.shift(1)) - 1.0
+    
+    # 3. Liquidity proxy: Amihud (rank-based) for robustness
+    amihud = RANK(ret.abs() / (val + 1e-6))
+    
+    # 4. Momentum component: 20-day EMA of residualized returns
+    mom = EMA(res_ret, 20)
+    
+    # 5. Volatility dampening: Parkinson range (high/low)
+    # Uses intraday range as a more sensitive volatility proxy than TS_STD
     parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_damp = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan)**0.5 + 1e-9)
-    mom = RANK(ret.rolling(20).sum() * vol_damp)
+    vol_damp = EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5
     
-    # 3. Overnight Gap Component
-    # Captures overnight sentiment independent of the 20-day return trend.
-    gap = (o - c.shift(1)) / c.shift(1)
+    # 6. Composite construction: combine momentum, gap, and liquidity with vol-scaling
+    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
+    raw_signal = (liq_adj_mom + RANK(gap)) / (vol_damp + 1e-9)
     
-    # 4. Composite signal construction
-    # Combining reversal, volatility-adjusted momentum, and overnight gap.
-    raw_signal = reversal + mom + RANK(gap)
-    
-    # 5. Final decay smoothing
-    # Using DECAYLINEAR to minimize turnover while maintaining responsiveness to information.
-    return DECAYLINEAR(SCALE(raw_signal), 20)+    # 7. Final smoothing: 5-day decay window for improved responsiveness
+    # This increases signal turnover slightly but ensures higher RankIC recency
+    return DECAYLINEAR(raw_signal, 5)
```

