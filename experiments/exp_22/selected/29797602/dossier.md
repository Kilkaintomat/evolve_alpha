# Фактор `29797602` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, RANK, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required fields for cross-sectional analysis
    h = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Trend component: Aroon-style recency of the high (20-bar window for faster responsiveness)
    trend_signal = IMAX(h, 20) / 20
    
    # 2. Microstructure component: Mean-reversion based on price deviation from VWAP
    # Stocks significantly above VWAP are expected to mean-revert
    micro_signal = -1.0 * (c / v.replace(0.0, np.nan))
    
    # 3. Volatility scaling: dampen signal in high-volatility, lower-quality regimes
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-6)
    
    # Combine signals with rank weighting for cross-sectional robustness
    raw_signal = RANK(trend_signal) + RANK(micro_signal)
    scaled_signal = raw_signal * vol_scale
    
    # Final cross-sectional normalization to ensure stable Ranking
    return SCALE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8616 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3004 | она же до штрафа за оборот |
| `rank_ic` | +0.0230 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5550 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2041 | RankICIR на окне допуска |
| `sharpe_val` | +0.4569 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6937 | Calmar там же |
| `mdd_val` | +0.3135 | максимальная просадка там же |
| `b2_sharpe` | +0.9051 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1507 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1036 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +175.5293 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6102 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d378185`; explore=`a5fa1a6c`; inspirations=`b835550b`, `bc75f191`

## Why this mutation
I am combining the persistent trend-following mechanism of the IMAX high-water mark with a contrarian microstructure filter to address the high autocorrelation and poor recency performance. By integrating a VWAP-to-Close reversal component, the factor gains market-neutral properties and reduces dependence on price-only data.

## Insights used
- mechanism_shift
- strategy_mutation
- feature_engineering

## Concrete changes from the parent
1. **Introduced a hybrid alpha signal combining trend-following (IMAX) with a microstructure reversal component (Close/VWAP).** — The original IMAX factor was highly persistent and lacked intraday microstructure sensitivity. Adding the inverse of the Close/VWAP ratio introduces a contrarian mechanism that improves rank IC and reduces style correlation.
2. **Scaled the signal by inverse volatility (TS_STD) to improve risk-adjusted positioning.** — Volatility-weighting prevents over-exposure to high-volatility, low-quality stocks, which stabilizes the factor's cross-sectional ranking and improves its recency-weighted metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `29797602` | 3 | evolved | +1.8616 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8d378185` | 2 | evolved | +0.7404 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8d378185.py
+++ child/29797602.py
@@ -1,26 +1,28 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DELTA, TS_CORR, LOG, TS_MEAN, DECAYLINEAR
+import numpy as np
+from helper import IMAX, TS_STD, RANK, SCALE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs: open, close, volume for price-volume interplay
-    o = panel['open'].unstack('secid')
+    # Unstack required fields for cross-sectional analysis
+    h = panel['high'].unstack('secid')
     c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # Normalize volume by 20-day mean to capture relative volume changes (liquidity-driven pressure)
-    # Adding a small epsilon to avoid division by zero
-    vol_norm = v / (TS_MEAN(v, 20) + 1e-6)
+    # 1. Trend component: Aroon-style recency of the high (20-bar window for faster responsiveness)
+    trend_signal = IMAX(h, 20) / 20
     
-    # Calculate rank of 2-day change in log relative volume
-    a = RANK(DELTA(LOG(vol_norm), 2))
+    # 2. Microstructure component: Mean-reversion based on price deviation from VWAP
+    # Stocks significantly above VWAP are expected to mean-revert
+    micro_signal = -1.0 * (c / v.replace(0.0, np.nan))
     
-    # Calculate rank of intraday return
-    b = RANK((c - o) / o)
+    # 3. Volatility scaling: dampen signal in high-volatility, lower-quality regimes
+    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-6)
     
-    # Use a slightly longer 10-day window for TS_CORR to capture a more persistent structure than the 6-day base
-    raw_signal = -1.0 * TS_CORR(a, b, 10)
+    # Combine signals with rank weighting for cross-sectional robustness
+    raw_signal = RANK(trend_signal) + RANK(micro_signal)
+    scaled_signal = raw_signal * vol_scale
     
-    # Smooth the resulting factor using DECAYLINEAR to lower churn and satisfy turnover constraints
-    # A 5-day linear decay balances sensitivity and stability
-    return DECAYLINEAR(raw_signal, 5)+    # Final cross-sectional normalization to ensure stable Ranking
+    return SCALE(scaled_signal)
```

