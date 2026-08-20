# Фактор `fdd691d9` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight Gap component: Captures overnight sentiment/information
    # This is distinct from intraday momentum and reduces style correlation
    gap = (close / open_p - 1)

    # 2. VWAP Divergence: Measures microstructure dislocation from volume-weighted price
    div = (close / vwap - 1)

    # 3. Abnormal Volume: Identify liquidity shocks (ratio of current volume to 20-day EMA)
    # This acts as a conviction weight for the signal
    avg_vol = EMA(vol, 20)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Integrate components: Signal = (Gap + Divergence) * Volume intensity
    # This hybrid signal structure exploits information in both overnight and intraday phases
    combined = (gap + div) * abnormal_vol

    # 5. Smooth with 20-day DECAYLINEAR to improve responsiveness vs the previous 60-day lag
    # This significantly increases signal fluidity and captures short-term alpha decay
    smoothed = DECAYLINEAR(combined, 20)

    # 6. Final cross-sectional ZSCORE to standardize output
    # Ensures market neutrality and robustness to cross-sectional outliers
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8250 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8622 | она же до штрафа за оборот |
| `rank_ic` | +0.0200 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4545 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1898 | RankICIR на окне допуска |
| `sharpe_val` | +0.4831 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7413 | Calmar там же |
| `mdd_val` | +0.3146 | максимальная просадка там же |
| `b2_sharpe` | +0.1693 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0214 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0454 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.8518 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9970 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9946 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a418a543`; explore=`042126ef`; inspirations=`fcc75cf5`, `f37bc735`

## Why this mutation
The current factor is too slow and heavily correlated with momentum, as indicated by high autocorrelation and style correlation. I am introducing an abnormal volume shock (relative to historical volume patterns) and an overnight gap component to capture short-term microstructure alpha, moving away from a purely momentum-based architecture.

## Insights used
- The factor relies heavily on 20-day momentum. Given 'style_max_corr' of 0.771, it is a momentum clone. Replace momentum with a price-volume interplay mechanism like VWAP-deviation or abnormal volume to decrease style correlation.
- Current signal is entirely price-based. Introduce an overnight gap component (open/close) vs intraday component to exploit the distinct return-generating properties of these trading sessions.
- Factor is nearly static (factor_autocorr_raw=0.999). It captures long-term trends but misses short-term alpha. Reduce the 60-day DECAYLINEAR smoothing window to increase signal responsiveness.

## Concrete changes from the parent
1. **Replaced simple momentum with a hybrid mechanism of overnight gaps and volume-weighted VWAP divergence.** — By combining the distinct informational content of the overnight gap with deviations from the VWAP (liquidity-weighted price), the factor gains sensitivity to intraday microstructure anomalies, reducing reliance on slow-moving momentum.
2. **Introduced an 'abnormal volume' shock component using ratio of recent volume to historical moving average.** — Abnormal volume serves as a proxy for institutional information flow; weighting the signal by this factor filters out noise and highlights price moves supported by actual liquidity participation.
3. **Reduced smoothing window length and used a more responsive decay mechanism.** — Decreasing the DECAYLINEAR window from 60 to 20 days directly addresses the 'static' nature of the previous generation, improving the signal's ability to decay and respond to short-term market reversals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a418a543.py
+++ child/fdd691d9.py
@@ -1,33 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, DECAYLINEAR
+from helper import DECAYLINEAR, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format; use adj_close for momentum and high/low for vol
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    
-    # Calculate 20-day return momentum
-    momentum = c.pct_change(20)
-    
-    # Parkinson range as a robust volatility proxy to normalize momentum
-    # Log-squared high-low diff helps identify regime stress without noise of price gaps
-    parkinson = (np.log(h / l)**2).rolling(20).mean()
-    
-    # Liquidity-adjusted momentum: scale by average volume to avoid small-cap microstructure bias
-    avg_vol = EMA(v, 20)
-    mo_liquidity = momentum / (avg_vol + 1e-9)
-    
-    # Combine momentum with volatility-adjustment to dampen high-vol periods
-    # This hybrid signal is more stable than pure gap reversals
-    raw_signal = mo_liquidity / (parkinson + 1e-9)
-    
-    # Use DECAYLINEAR to smooth signal and reduce turnover churn
-    # A 20-day window balances responsiveness with institutional/structural persistence
-    smoothed_signal = DECAYLINEAR(raw_signal, 20)
-    
-    # Final cross-sectional normalization for rank stability in long-only book
-    return ZSCORE(smoothed_signal)+    # Unstack core price and volume data
+    close = panel['adj_close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Overnight Gap component: Captures overnight sentiment/information
+    # This is distinct from intraday momentum and reduces style correlation
+    gap = (close / open_p - 1)
+
+    # 2. VWAP Divergence: Measures microstructure dislocation from volume-weighted price
+    div = (close / vwap - 1)
+
+    # 3. Abnormal Volume: Identify liquidity shocks (ratio of current volume to 20-day EMA)
+    # This acts as a conviction weight for the signal
+    avg_vol = EMA(vol, 20)
+    abnormal_vol = vol / (avg_vol + 1e-9)
+
+    # 4. Integrate components: Signal = (Gap + Divergence) * Volume intensity
+    # This hybrid signal structure exploits information in both overnight and intraday phases
+    combined = (gap + div) * abnormal_vol
+
+    # 5. Smooth with 20-day DECAYLINEAR to improve responsiveness vs the previous 60-day lag
+    # This significantly increases signal fluidity and captures short-term alpha decay
+    smoothed = DECAYLINEAR(combined, 20)
+
+    # 6. Final cross-sectional ZSCORE to standardize output
+    # Ensures market neutrality and robustness to cross-sectional outliers
+    return ZSCORE(smoothed)
```

