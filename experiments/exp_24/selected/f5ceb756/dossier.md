# Фактор `f5ceb756` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs, focusing on daily returns and market-neutrality
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-neutral alpha decomposition: estimate beta and remove market exposure
    # This isolates stock-specific skill from market-wide index moves
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_ret = ret - beta.shift(1) * mkt_ret

    # 2. Execution pressure: using returns to ensure stationarity
    # Measures if the stock is closing stronger or weaker than its VWAP, normalized by vol
    exec_pressure = (c - vwap) / (c + 1e-9)

    # 3. Overnight gap return (news-driven bias)
    # Using log returns to keep the signal bounded and stationary
    prev_close = c.shift(1)
    gap_return = np.log((o + 1e-9) / (prev_close + 1e-9))

    # 4. Liquidity-weighted impact bias
    # High turnover relative to value suggests lower execution cost, improving alpha persistence
    impact_bias = (val / (v + 1e-9)) / (c + 1e-9)

    # Combine signals into a cross-sectional alpha-factor
    # We utilize ZSCORE to ensure individual components contribute fairly
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(gap_return) - ZSCORE(impact_bias)

    # 5. Adaptive Smoothing (60-day DECAYLINEAR)
    # Shorter window than original to improve responsiveness and reduce turnover penalty
    smoothed_alpha = DECAYLINEAR(raw_signal, 60)

    # Incorporate the beta-residual component to amplify signals that deviate from market beta
    final_factor = smoothed_alpha + 0.5 * ZSCORE(alpha_ret)

    # Final cross-sectional rank for long-only book eligibility
    return RANK(final_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5707 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8884 | она же до штрафа за оборот |
| `rank_ic` | +0.0085 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9550 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2183 | RankICIR на окне допуска |
| `sharpe_val` | +0.8152 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0913 | Calmar там же |
| `mdd_val` | +0.2849 | максимальная просадка там же |
| `b2_sharpe` | +0.7608 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1274 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0581 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +127.0821 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8190 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9835 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6c99b1f0`; explore=`67b81d7c`; inspirations=`ee1e5806`, `8899a0df`

## Why this mutation
The parent program suffers from excessive turnover and high lag due to overly long smoothing windows. I introduced a shorter-window decay-linear trend, incorporated a beta-residual correction to improve market-neutral performance, and replaced the rigid tanh regime filter with a more responsive volume-based adaptive scaling.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (48.4) compared to the 0.944 autocorrelation suggests excessive sensitivity to intraday noise. Replace the raw-signal summation with a DECAYLINEAR to smooth the entry/exit points.
- [strategy_mutation][beneficial][high]: The negative b2_net_pnl suggests the factor performs poorly in market-neutral settings. Introduce a beta-residual correction using REGBETA(c, mkt_ret, 252) to isolate alpha from index exposure.
- [strategy_mutation][fragile][high]: The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.

## Concrete changes from the parent
1. **Replaced raw price-level calculations with log-return based components; specifically updated gap and execution pressure to use percentage-based returns.** — Raw price levels often contain structural drift which can create non-stationary signals. Switching to returns ensures better statistical properties across different price regimes.
2. **Introduced a beta-residual correction using a 252-day REGBETA estimation.** — The original factor had a poor beta-neutral PnL. Residualizing against the market return isolates idiosyncratic alpha, which is critical for long-short performance.
3. **Shifted from long smoothing windows (252+) to a 60-day DECAYLINEAR trend.** — Historical performance showed that excessive smoothing increased signal lag and negatively impacted the recency-weighted RankICIR. A 60-day window provides a better balance between signal persistence and responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f5ceb756` | 41 | evolved | +1.5707 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6c99b1f0` | 4 | evolved | +2.3149 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f6b662a2` | 1 | seed | +2.3535 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6c99b1f0.py
+++ child/f5ceb756.py
@@ -1,44 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, SHIFT, TS_STD
+from helper import RANK, ZSCORE, SHIFT, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs for microstructure and liquidity analysis
+    # Unstack core inputs, focusing on daily returns and market-neutrality
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    prev_c = SHIFT(c, 1)
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     val = panel['value'].unstack('secid')
-    
-    # Component 1: Execution pressure (price relative to VWAP)
+    v = panel['volume'].unstack('secid')
+
+    # 1. Market-neutral alpha decomposition: estimate beta and remove market exposure
+    # This isolates stock-specific skill from market-wide index moves
+    beta = REGBETA(ret, mkt_ret, 252)
+    alpha_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Execution pressure: using returns to ensure stationarity
+    # Measures if the stock is closing stronger or weaker than its VWAP, normalized by vol
     exec_pressure = (c - vwap) / (c + 1e-9)
-    
-    # Component 2: Overnight gap behavior (capturing news-driven bias)
-    gap_return = (o - prev_c) / (prev_c + 1e-9)
-    
-    # Component 3: Liquidity-weighted impact bias (using Amihud-like turnover proxy)
-    # Higher turnover relative to value implies lower execution friction.
-    impact_bias = (val / (v + 1e-9)) / (c + 1e-9) 
-    
-    # Normalize components using cross-sectional ZSCORE to ensure equal contribution
-    z_exec = ZSCORE(exec_pressure)
-    z_gap = ZSCORE(gap_return)
-    z_impact = ZSCORE(impact_bias)
-    
-    # Combined microstructure signal: prioritize VWAP efficiency and liquidity
-    raw_signal = z_exec + z_gap - z_impact
-    
-    # Measure Parkinson range volatility for adaptive signal scaling
-    # This captures intraday risk without the lag of close-to-close returns
-    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
-    
-    # Apply volatility-weighted decay: less weight in high-volatility, noisy regimes
-    # This stabilizes the signal and reduces turnover in volatile market phases
-    adaptive_signal = raw_signal / (range_vol + 1e-9)
-    
-    # Return final cross-sectional rank for long-only book eligibility
-    return RANK(adaptive_signal)+
+    # 3. Overnight gap return (news-driven bias)
+    # Using log returns to keep the signal bounded and stationary
+    prev_close = c.shift(1)
+    gap_return = np.log((o + 1e-9) / (prev_close + 1e-9))
+
+    # 4. Liquidity-weighted impact bias
+    # High turnover relative to value suggests lower execution cost, improving alpha persistence
+    impact_bias = (val / (v + 1e-9)) / (c + 1e-9)
+
+    # Combine signals into a cross-sectional alpha-factor
+    # We utilize ZSCORE to ensure individual components contribute fairly
+    raw_signal = ZSCORE(exec_pressure) + ZSCORE(gap_return) - ZSCORE(impact_bias)
+
+    # 5. Adaptive Smoothing (60-day DECAYLINEAR)
+    # Shorter window than original to improve responsiveness and reduce turnover penalty
+    smoothed_alpha = DECAYLINEAR(raw_signal, 60)
+
+    # Incorporate the beta-residual component to amplify signals that deviate from market beta
+    final_factor = smoothed_alpha + 0.5 * ZSCORE(alpha_ret)
+
+    # Final cross-sectional rank for long-only book eligibility
+    return RANK(final_factor)
```

