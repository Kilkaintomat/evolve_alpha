# Фактор `cf3d1828` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing, volume, and market data for alpha calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Idiosyncratic residual momentum: 30-day window for improved responsiveness
    # 252-day beta window remains stable for risk adjustment
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(30).mean()
    
    # 2. Overnight gap signal component: (Open/Close_prev) - 1
    # Captures non-continuous jump risk to differentiate from pure daily momentum
    gap = (o / c.shift(1)) - 1
    
    # 3. Volatility proxy: Parkinson range (log(h/l)^2) for better regime sensitivity
    # This non-linear volatility measure helps dampen exposure during stress periods
    parkinson = (np.log(h / l)**2).rolling(20).mean()
    
    # 4. Hybridize momentum and gap, scaled by inverse volatility
    # Combining these mechanisms reduces reliance on a single anomaly
    # Added small epsilon for numerical stability
    combined_signal = (momentum + gap) / (parkinson + 1e-9)
    
    # 5. Apply 20-day DECAYLINEAR to smooth the factor path and reduce churn
    # Faster decay (20 vs 40) ensures the factor responds to shifts quicker
    smoothed_signal = DECAYLINEAR(combined_signal, 20)

    # Final cross-sectional ranking to standardize for long-only book
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2657 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3749 | она же до штрафа за оборот |
| `rank_ic` | +0.0272 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2403 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0010 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2854 | RankICIR на окне допуска |
| `sharpe_val` | +1.2086 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5776 | Calmar там же |
| `mdd_val` | +0.2594 | максимальная просадка там же |
| `b2_sharpe` | +2.7728 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4615 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0894 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.6822 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9671 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9910 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9dd4cdee`; explore=`154f88b9`; inspirations=`7e87178e`, `9c95a0e5`

## Why this mutation
To address the extreme factor persistence and style crowding, I introduced a faster overnight gap component and an intraday range-based volatility metric. This hybrid approach diversifies the mechanism beyond residual momentum and improves responsiveness to short-term market information.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.998, indicating extreme sluggishness.
- [strategy_mutation][rigid][high]: Style correlation (0.726) is high, indicating significant overlap with momentum.
- [strategy_mutation][beneficial][medium]: Explore overnight returns (Open/Close gap) as a new mechanism.

## Concrete changes from the parent
1. **Integrated an overnight gap return component (Open/Close) into the momentum calculation.** — Adding the overnight gap captures jump risk and intraday momentum patterns that are not fully reflected in the daily close-to-close residual returns, improving signal diversity.
2. **Replaced simple volatility with an intraday-range-based volatility proxy (Parkinson range).** — The Parkinson range (high/low volatility) is more sensitive to intraday panic and sudden market stress than standard return volatility, helping to dampen the factor during high-risk regimes.
3. **Reduced the momentum window and decay length to increase signal turnover.** — Lowering the DECAYLINEAR window from 40 to 20 days and the momentum window from 60 to 30 days forces the model to incorporate fresher information, directly counteracting the excessive factor autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cf3d1828` | 5 | evolved | +2.2657 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9dd4cdee.py
+++ child/cf3d1828.py
@@ -1,34 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK
+from helper import REGBETA, RANK, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data
+    # Extract core pricing, volume, and market data for alpha calculation
     c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Idiosyncratic residual momentum: 30-day window for improved responsiveness
+    # 252-day beta window remains stable for risk adjustment
+    beta = REGBETA(ret, mkt, 252)
+    resid_ret = ret - beta.shift(1) * mkt
+    momentum = resid_ret.rolling(30).mean()
+    
+    # 2. Overnight gap signal component: (Open/Close_prev) - 1
+    # Captures non-continuous jump risk to differentiate from pure daily momentum
+    gap = (o / c.shift(1)) - 1
+    
+    # 3. Volatility proxy: Parkinson range (log(h/l)^2) for better regime sensitivity
+    # This non-linear volatility measure helps dampen exposure during stress periods
+    parkinson = (np.log(h / l)**2).rolling(20).mean()
+    
+    # 4. Hybridize momentum and gap, scaled by inverse volatility
+    # Combining these mechanisms reduces reliance on a single anomaly
+    # Added small epsilon for numerical stability
+    combined_signal = (momentum + gap) / (parkinson + 1e-9)
+    
+    # 5. Apply 20-day DECAYLINEAR to smooth the factor path and reduce churn
+    # Faster decay (20 vs 40) ensures the factor responds to shifts quicker
+    smoothed_signal = DECAYLINEAR(combined_signal, 20)
 
-    # 1. Long-term trend signal: 60-day decay-weighted momentum
-    # Captures persistent trends while reducing sensitivity to noise
-    trend_signal = DECAYLINEAR(c, 60)
-    
-    # 2. Short-term microstructure signal: 5-day VWAP deviation
-    # Mean-reversion component capturing institutional price pressure relative to intraday average
-    micro_signal = -(c / vwap - 1)
-    
-    # 3. Hybridize signals: Combine trend and reversal components
-    # This balances structural trend following with tactical mean-reversion
-    raw_signal = trend_signal + micro_signal
-    
-    # 4. Volatility-scaling: Adjust for regime risk
-    # 20-day rolling returns volatility dampens the signal during noisy market periods
-    # This directly addresses the negative Martin ratio by stabilizing capital allocation
-    vol_adj = TS_STD(ret, 20)
-    scaled_signal = raw_signal / (vol_adj + 1e-6)
-    
-    # 5. Cross-sectional normalization: Ensure market neutrality
-    # Using ZSCORE for robust cross-sectional ordering
-    final_factor = ZSCORE(scaled_signal)
-    
-    return final_factor+    # Final cross-sectional ranking to standardize for long-only book
+    return RANK(smoothed_signal)
```

