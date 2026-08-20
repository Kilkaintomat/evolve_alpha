# Фактор `154f88b9` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, TS_MEAN, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume data for alpha calculation
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate idiosyncratic residual momentum (idiosyncratic trend component)
    # 252-day beta window ensures stable risk adjustment against IMOEX
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(60).mean()
    
    # Corwin-Schultz spread estimator: log-based high/low ratio proxy
    # Captures microstructure frictions that momentum ignores, improving style_max_corr
    spread = (np.log(h) - np.log(l))**2
    spread_smooth = spread.rolling(20).mean()
    
    # Combine momentum and spread to isolate liquidity-driven price discovery
    # Using spread as a penalty on momentum to avoid illiquid, noisy assets
    raw_signal = RANK(momentum) / (spread_smooth + 1e-9)
    
    # Apply 40-day DECAYLINEAR to smooth the factor path and reduce churn
    # This balances the high autocorrelation (0.993) towards a more active regime
    final_factor = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional ranking to standardize the signal for the long-only book
    return RANK(final_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5905 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6177 | она же до штрафа за оборот |
| `rank_ic` | +0.0314 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.6448 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3771 | RankICIR на окне допуска |
| `sharpe_val` | +0.9706 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3504 | Calmar там же |
| `mdd_val` | +0.2409 | максимальная просадка там же |
| `b2_sharpe` | +2.2160 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4261 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1759 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.8816 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9983 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9811 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9356c710`; explore=`65992e8d`; inspirations=`1a05e225`, `d0474f9f`

## Why this mutation
The parent strategy is highly effective but plagued by excessive turnover and high factor autocorrelation. By introducing a Corwin-Schultz spread proxy to capture structural microstructure frictions and applying deeper decay smoothing, we aim to stabilize the ranking and reduce churn while preserving the strong RankICIR.

## Insights used
- Factor autocorrelation of 0.993 is too high, leading to signal_turnover_ann of 19.0.
- Replace with Corwin-Schultz spread estimator derived from daily high/low to capture microstructure frictions, providing a structural reason to persist compared to momentum.
- Current signal relies heavily on 60-day residual momentum (rank_ic=0.0347), which is a saturated category.

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread estimator as an additional liquidity-friction feature to diversify away from pure momentum.** — Corwin-Schultz estimates the bid-ask spread from high/low ratios, providing a structural alpha source linked to microstructure frictions rather than price trends, which helps lower style correlation.
2. **Adjusted DECAYLINEAR smoothing window to 40 days and applied it to the combined signal.** — The original factor was too slow (autocorr 0.99) but also sensitive to noise. Increasing the decay window aligns the information horizon with the market's structural persistence while smoothing out transient microstructure noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `154f88b9` | 4 | evolved | +2.5905 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9356c710.py
+++ child/154f88b9.py
@@ -1,23 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import IMAX, ZSCORE
+import numpy as np
+from helper import REGBETA, TS_MEAN, RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format (time x secid) for cross-sectional operations
-    h = panel["high"].unstack("secid")
-    c = panel["close"].unstack("secid")
-    vwap = panel["vwap"].unstack("secid")
+    # Extract core pricing and volume data for alpha calculation
+    adj_c = panel['adj_close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     
-    # Factor component 1: Aroon-style recency of the 10-day high (price momentum/exhaustion indicator)
-    price_recency = IMAX(h, 10) / 10
+    # Calculate idiosyncratic residual momentum (idiosyncratic trend component)
+    # 252-day beta window ensures stable risk adjustment against IMOEX
+    beta = REGBETA(ret, mkt, 252)
+    resid_ret = ret - beta.shift(1) * mkt
+    momentum = resid_ret.rolling(60).mean()
     
-    # Factor component 2: Microstructure pressure (Close vs VWAP deviation)
-    # Captures liquidity exhaustion at the end of the day relative to the average traded price
-    pressure = c / vwap - 1.0
+    # Corwin-Schultz spread estimator: log-based high/low ratio proxy
+    # Captures microstructure frictions that momentum ignores, improving style_max_corr
+    spread = (np.log(h) - np.log(l))**2
+    spread_smooth = spread.rolling(20).mean()
     
-    # Combine price-recency with microstructure pressure to identify potential mean-reverting anomalies
-    # We use a combined signal to dampen the noise of a pure 10-day high signal
-    raw_signal = price_recency - pressure
+    # Combine momentum and spread to isolate liquidity-driven price discovery
+    # Using spread as a penalty on momentum to avoid illiquid, noisy assets
+    raw_signal = RANK(momentum) / (spread_smooth + 1e-9)
     
-    # Normalize across the cross-section to stabilize weights and improve robustness
-    return ZSCORE(raw_signal)+    # Apply 40-day DECAYLINEAR to smooth the factor path and reduce churn
+    # This balances the high autocorrelation (0.993) towards a more active regime
+    final_factor = DECAYLINEAR(raw_signal, 40)
+
+    # Final cross-sectional ranking to standardize the signal for the long-only book
+    return RANK(final_factor)
```

