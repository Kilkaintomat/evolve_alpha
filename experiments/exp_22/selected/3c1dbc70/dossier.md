# Фактор `3c1dbc70` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    
    # 1. Trend component: 60-day residual momentum (using adj_close for returns)
    ret = adj_c.pct_change(1)
    mkt = panel['mkt_ret'].unstack('secid')
    # Use 60-day window to align with momentum horizon
    from helper import REGBETA
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt
    trend = EMA(res_ret, 60)
    
    # 2. Liquidity shock: Relative turnover vs 60-day average
    # Captures microstructure shifts independent of price momentum
    med_vol = TS_MEAN(v, 60)
    rel_vol = (v / med_vol.replace(0.0, np.nan)).clip(0, 5)
    
    # 3. Volatility normalization: 20-day Parkinson range
    # Shorter window to allow dynamic weighing of noise-prone regimes
    park = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    vol_adj = 1.0 / (TS_MEAN(park, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
    
    # 4. Composite Alpha: Non-linear interaction
    # Combine trend and liquidity components, rank-normalized, scaled by volatility
    raw_signal = (RANK(trend) + RANK(rel_vol)) * vol_adj
    
    # 5. Temporal Smoothing: 60-day DecayLinear
    # Balances persistence with the need for turnover control
    return DECAYLINEAR(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3612 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3889 | она же до штрафа за оборот |
| `rank_ic` | +0.0339 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.5325 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3655 | RankICIR на окне допуска |
| `sharpe_val` | +0.9346 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2331 | Calmar там же |
| `mdd_val` | +0.2576 | максимальная просадка там же |
| `b2_sharpe` | +1.8768 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3672 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1616 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.0813 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9984 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9929 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f7fd1e3a`; explore=`6ce92d29`; inspirations=`64a9f372`, `4ab2ded5`

## Why this mutation
The factor currently suffers from high style correlation and poor Martin recency. I am introducing a liquidity-shock metric (relative turnover) and replacing the static trend components with a dynamic volatility-adjusted structure to improve regime robustness and decouple from standard momentum.

## Insights used
- style_diversification
- microstructure_expansion
- mechanism_mutation

## Concrete changes from the parent
1. **Introduced liquidity shock metric: relative turnover (current volume / 60-day median volume).** — This captures structural volume anomalies that indicate potential liquidity exhaustion or institutional accumulation, adding uncorrelated alpha to the residual-momentum blend.
2. **Replaced static summation with a volatility-adjusted rank interaction.** — Using a 20-day Parkinson-weighted scalar inside the rank-space allows the model to dynamically de-emphasize high-noise segments, directly addressing the poor Martin recency caused by inconsistent performance across regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3c1dbc70` | 11 | evolved | +3.3612 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f7fd1e3a` | 7 | evolved | +3.6530 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ae30a5f4` | 6 | evolved | +1.5113 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f7fd1e3a.py
+++ child/3c1dbc70.py
@@ -1,33 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, TS_STD
+from helper import RANK, EMA, DECAYLINEAR, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking required data for cross-sectional operations
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    # Unstack core data for cross-sectional operations
+    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     adj_c = panel['adj_close'].unstack('secid')
-
-    # 1. Beta-Residual Return: Isolate idiosyncratic component. Using 250-day window for stable beta estimate.
-    beta = REGBETA(ret, mkt_ret, 250)
-    res_ret = ret - beta.shift(1) * mkt_ret
-
-    # 2. Parkinson Volatility: Measure structural daily noise. High range often precedes drift reversal.
-    parkinson = np.log(h / l + 1e-6)
     
-    # 3. Structural Momentum Signal: 60-day trend of residual returns normalized by Parkinson vol.
-    # This hybrid captures the 'quality' of the momentum, favoring low-volatility trends.
-    trend = EMA(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)
-
-    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
-    # Combining trend persistence with a contrarian range-volatility component.
-    raw_signal = RANK(trend) - RANK(parkinson)
-
-    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn (turnover_reg).
-    # This moves the factor into the 'slow/stable' category to avoid transaction cost penalties.
-    final_factor = EMA(raw_signal, 40)
-
-    return final_factor+    # 1. Trend component: 60-day residual momentum (using adj_close for returns)
+    ret = adj_c.pct_change(1)
+    mkt = panel['mkt_ret'].unstack('secid')
+    # Use 60-day window to align with momentum horizon
+    from helper import REGBETA
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ret - beta.shift(1) * mkt
+    trend = EMA(res_ret, 60)
+    
+    # 2. Liquidity shock: Relative turnover vs 60-day average
+    # Captures microstructure shifts independent of price momentum
+    med_vol = TS_MEAN(v, 60)
+    rel_vol = (v / med_vol.replace(0.0, np.nan)).clip(0, 5)
+    
+    # 3. Volatility normalization: 20-day Parkinson range
+    # Shorter window to allow dynamic weighing of noise-prone regimes
+    park = (np.log(h / l)**2) / (4.0 * np.log(2.0))
+    vol_adj = 1.0 / (TS_MEAN(park, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    
+    # 4. Composite Alpha: Non-linear interaction
+    # Combine trend and liquidity components, rank-normalized, scaled by volatility
+    raw_signal = (RANK(trend) + RANK(rel_vol)) * vol_adj
+    
+    # 5. Temporal Smoothing: 60-day DecayLinear
+    # Balances persistence with the need for turnover control
+    return DECAYLINEAR(raw_signal, 60)
```

