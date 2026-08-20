# Фактор `dba62dca` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for microstructure analysis
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Intraday Microstructure: VWAP divergence
    # Measures price pressure relative to the daily volume-weighted average
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight Mechanism: Gap returns
    # Capture overnight information not reflected in intraday VWAP
    gap = (o / SHIFT(c, 1)) - 1.0
    
    # 3. Parkinson Volatility normalization
    # Use high-low range to dampen noisy, high-volatility price moves
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))
    
    # 4. Signed Volume-Return Correlation
    # Differentiates between bullish/bearish conviction using local flow
    vol_conviction = TS_CORR(ret, v, 20)
    
    # 5. Integrated Signal Construction
    # Combining VWAP pressure and overnight gaps with conviction-based scaling
    # Parkinson vol dampens volatility spikes to improve tail risk
    raw_signal = (price_pressure + gap) * vol_conviction / (EMA(parkinson_vol, 60) + 1e-9)

    # 6. Persistence Optimization: 45-day EMA
    # Reduces turnover while keeping the factor responsive to market changes
    smoothed_alpha = EMA(raw_signal, 45)

    # 7. Final ranking for cross-sectional stability
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.1554 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.0277 | она же до штрафа за оборот |
| `rank_ic` | +0.0107 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0356 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1347 | RankICIR на окне допуска |
| `sharpe_val` | +0.0813 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3536 | Calmar там же |
| `mdd_val` | +0.3911 | максимальная просадка там же |
| `b2_sharpe` | -0.2267 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0296 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0106 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.0591 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9501 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`011484b2`; explore=`f03adbcc`; inspirations=`2f52a0ce`, `71e7c02f`

## Why this mutation
This evolution combines microstructure mean-reversion with an overnight gap mechanism to improve signal Alpha. By diversifying the signal source beyond pure VWAP divergence and utilizing a more responsive EMA, we aim to improve RankIC/RankICIR while maintaining low turnover.

## Insights used
- The signal uses (Close-VWAP)/Close, which captures intraday mean-reversion. Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- The Parkinson volatility normalizer is effective. Introduce a signed term, such as the correlation between returns and volume, to differentiate between bullish vs bearish liquidity-driven pressure.
- High factor_autocorr_raw (0.974) and low signal_turnover_ann suggest the signal is very slow. The EMA(60) smoothing is aggressive, potentially lagging behind microstructure changes. Reduce smoothing to improve RankIC/RankICIR.

## Concrete changes from the parent
1. **Integration of overnight gap normalized by Parkinson volatility.** — Adding (Open/Shift(Close,1)-1) captures overnight frictions that are independent of intraday VWAP pressure, increasing the signal's information content.
2. **Reduced EMA smoothing horizon from 60 to 45.** — Slightly decreasing the smoothing window allows the factor to catch regime shifts and microstructure trends faster, improving RankIC and decay horizon metrics.
3. **Added signed volume-return correlation interaction.** — Weighting the signal by the sign of the local volume-return correlation helps distinguish between liquidity-driven mean reversion and trend continuation, reducing noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dba62dca` | 17 | evolved | -1.1554 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/011484b2.py
+++ child/dba62dca.py
@@ -1,24 +1,43 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, ZSCORE, SHIFT
+import numpy as np
+from helper import RANK, EMA, TS_MEAN, TS_CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data to wide format for cross-sectional operations
+    # Core data extraction for microstructure analysis
+    o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Intraday Microstructure: VWAP divergence
+    # Measures price pressure relative to the daily volume-weighted average
+    price_pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Overnight Mechanism: Gap returns
+    # Capture overnight information not reflected in intraday VWAP
+    gap = (o / SHIFT(c, 1)) - 1.0
     
-    # Calculate 20-day price momentum (trend discovery)
-    momentum = c - SHIFT(c, 20)
+    # 3. Parkinson Volatility normalization
+    # Use high-low range to dampen noisy, high-volatility price moves
+    log_range = np.log(h / (l + 1e-9))
+    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))
     
-    # Calculate abnormal volume to proxy liquidity conviction (60-day window)
-    # This weights signal strength by relative execution pressure
-    avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
+    # 4. Signed Volume-Return Correlation
+    # Differentiates between bullish/bearish conviction using local flow
+    vol_conviction = TS_CORR(ret, v, 20)
     
-    # Combine momentum with volume convinction to ensure signal robustness
-    # This filters out low-liquidity noise that drives spurious turnover
-    signal = momentum * abnormal_vol
-    
-    # Return cross-sectional ZSCORE to normalize the factor distribution
-    # This ensures the ranking is stable and respects cross-sectional constraints
-    return ZSCORE(signal)+    # 5. Integrated Signal Construction
+    # Combining VWAP pressure and overnight gaps with conviction-based scaling
+    # Parkinson vol dampens volatility spikes to improve tail risk
+    raw_signal = (price_pressure + gap) * vol_conviction / (EMA(parkinson_vol, 60) + 1e-9)
+
+    # 6. Persistence Optimization: 45-day EMA
+    # Reduces turnover while keeping the factor responsive to market changes
+    smoothed_alpha = EMA(raw_signal, 45)
+
+    # 7. Final ranking for cross-sectional stability
+    return RANK(smoothed_alpha)
```

