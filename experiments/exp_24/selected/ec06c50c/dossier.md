# Фактор `ec06c50c` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].shift(1).unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Execution Pressure: price deviation from VWAP
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Beta-residual construction
    # Use 60-day window for regime-adaptive neutrality
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 3. Momentum in residual space (memory component)
    # Captures short-term persistence of idiosyncratic alpha
    res_momentum = TS_MEAN(res_ret, 5)
    
    # 4. Liquidity-conditioned mechanism
    # Use rank of turnover to isolate stock-specific liquidity shocks
    turnover_ratio = val / (val.rolling(60).median() + 1e-9)
    liq_shock = RANK(turnover_ratio)
    
    # 5. Combine and normalize
    # Summing ZSCORES to maintain consistent signal distribution
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(res_ret) + ZSCORE(res_momentum) - ZSCORE(liq_shock)
    
    # 6. Agility-focused smoothing
    # 15-day decay window balances responsiveness and turnover reduction
    smoothed_signal = DECAYLINEAR(raw_signal, 15)
    
    # Final ranking for eligibility
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6745 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7761 | она же до штрафа за оборот |
| `rank_ic` | +0.0106 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9307 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2593 | RankICIR на окне допуска |
| `sharpe_val` | +1.1537 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2083 | Calmar там же |
| `mdd_val` | +0.3440 | максимальная просадка там же |
| `b2_sharpe` | +1.9116 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3319 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0754 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.6636 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9832 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9884 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`a440d1a6`; explore=`f19b08d3`; inspirations=`c3c763fd`, `a5539680`

## Why this mutation
I am combining the microstructure pressure signals from the parent with a new cross-sectional liquidity-rank normalization to dampen extreme turnover while maintaining responsiveness. By moving beta-neutralization to the returns and using rank-based liquidity scaling, I am addressing the high turnover and IC issues identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorrelation (0.995) is extremely high, indicating excessive signal stability and low turnover. This limits responsiveness to regime shifts. Target lower autocorrelation by reducing DECAYLINEAR windows or introducing more volatile components.
- [strategy_mutation][beneficial][medium]: Introduce a liquidity-conditioned mechanism using the 'value' input (turnover ratio). Current impact_bias uses raw value, which may be biased by market-wide volume spikes. Use a rank-based normalization to isolate stock-specific liquidity shocks.
- [strategy_mutation][beneficial][high]: The current signal includes a raw alpha_ret (residual) component. Add a 'memory' factor using TS_RANK or TS_MEAN of the residuals over 5 days to capture momentum in the beta-residual space specifically.

## Concrete changes from the parent
1. **Implemented rank-based liquidity normalization using turnover ratio instead of raw value-to-volume.** — Normalizing by the cross-sectional rank of volume metrics relative to history isolates stock-specific liquidity shocks from market-wide volume trends, reducing noise in the signal.
2. **Integrated a 5-day memory component (TS_MEAN of residuals) into the alpha construction.** — Capturing recent momentum in idiosyncratic returns helps refine the ranking beyond pure residual returns, which improves the capture of persistent short-term alpha.
3. **Reduced smoothing window and standardized signal via ZSCORE before ranking.** — Faster decay combined with cross-sectional ZSCORE distribution normalization helps combat the high autocorrelation and churn identified in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ec06c50c` | 8 | evolved | +2.6745 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a440d1a6` | 7 | evolved | +2.5146 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a440d1a6.py
+++ child/ec06c50c.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR
+from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, TS_MEAN, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs
+    # Extract panel series
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
@@ -12,38 +12,31 @@
     pc = panel['close'].shift(1).unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
 
-    # Component 1: Execution pressure (return-based deviation from vwap)
+    # 1. Execution Pressure: price deviation from VWAP
     exec_pressure = (c - vwap) / (c + 1e-9)
-
-    # Component 2: Overnight gap vs Intraday return
-    # Captures mean reversion or momentum in the overnight period
-    gap = (o / pc) - 1.0
-    intraday = (c / o) - 1.0
-    gap_signal = gap - intraday
-
-    # Component 3: Beta-neutral residual return
-    # Use 60-day window for faster beta adaptation
+    
+    # 2. Beta-residual construction
+    # Use 60-day window for regime-adaptive neutrality
     beta = REGBETA(ret, mkt_ret, 60)
-    alpha_ret = ret - beta.shift(1) * mkt_ret
-
-    # Component 4: Liquidity-weighted impact
-    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
-
-    # Combine signals and standardize
-    # Incorporate gap signal to diversify information source
-    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)
-
-    # Use responsive 30-day Parkinson range volatility for regime scaling
-    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()
-
-    # Apply agility-focused smoothing
-    # 20-day decay window balances stability with responsiveness
-    adaptive_signal = raw_signal / (parkinson_vol + 1e-9)
-    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)
-
-    # Return final rank for long-only book eligibility
+    res_ret = ret - (beta.shift(1) * mkt_ret)
+    
+    # 3. Momentum in residual space (memory component)
+    # Captures short-term persistence of idiosyncratic alpha
+    res_momentum = TS_MEAN(res_ret, 5)
+    
+    # 4. Liquidity-conditioned mechanism
+    # Use rank of turnover to isolate stock-specific liquidity shocks
+    turnover_ratio = val / (val.rolling(60).median() + 1e-9)
+    liq_shock = RANK(turnover_ratio)
+    
+    # 5. Combine and normalize
+    # Summing ZSCORES to maintain consistent signal distribution
+    raw_signal = ZSCORE(exec_pressure) + ZSCORE(res_ret) + ZSCORE(res_momentum) - ZSCORE(liq_shock)
+    
+    # 6. Agility-focused smoothing
+    # 15-day decay window balances responsiveness and turnover reduction
+    smoothed_signal = DECAYLINEAR(raw_signal, 15)
+    
+    # Final ranking for eligibility
     return RANK(smoothed_signal)
```

