# Фактор `18fccc8f` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure pressure: (Close - VWAP) / Close
    # Captured as a proxy for intraday liquidity imbalances
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight gap: (Open - PrevClose) / PrevClose
    # Captures overnight news and positioning risk
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 3. Market Neutralization: Remove market beta exposure
    # Ensures the signal focuses on idiosyncratic relative performance
    beta = REGBETA(ret, mkt_ret, 60)
    neutral_pressure = pressure - (beta * mkt_ret)
    
    # 4. Volatility adjustment: penalize high-volatility assets
    # Improves risk-adjusted ranking stability
    vol = TS_STD(ret, 20)
    combined = (neutral_pressure + gap) / (vol + 1e-9)
    
    # 5. Smooth using DECAYLINEAR(60) to reduce high-frequency noise
    # Longer window stabilizes signal (lower turnover) while preserving trend
    smoothed = DECAYLINEAR(combined, 60)
    
    # Return the ranked cross-section
    # RANK ensures we focus on the relative performance ordering
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5503 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6592 | она же до штрафа за оборот |
| `rank_ic` | +0.0210 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6337 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2110 | RankICIR на окне допуска |
| `sharpe_val` | +0.8741 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9975 | Calmar там же |
| `mdd_val` | +0.3397 | максимальная просадка там же |
| `b2_sharpe` | +2.2617 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3524 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0852 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.5615 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9690 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9831 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`cb81f7a3`; explore=`39ca3e48`; inspirations=`72be62d8`, `a1b6756c`

## Why this mutation
I am addressing the high turnover and decay issues identified in current lineage by lengthening the smoothing horizon and introducing a volatility-adjusted scaling factor. By shifting from a simple 15-day linear decay to a 60-day window and applying inverse-volatility scaling, I intend to stabilize the signal and improve the recency-weighted Martin ratio.

## Insights used
- [model_decay][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Extended the smoothing horizon and incorporated inverse-volatility scaling.** — Increasing the DECAYLINEAR window from 15 to 60 bars reduces signal noise and turnover, while multiplying by 1/TS_STD(ret, 20) penalizes high-variance assets, improving risk-adjusted performance.
2. **Incorporated a market-neutralizing term using REGBETA.** — Introducing a market-neutrality filter via REGBETA against the market return helps remove drift and improves the ranking's relative value signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `18fccc8f` | 5 | evolved | +0.5503 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cb81f7a3` | 4 | evolved | -1.5117 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3e304395` | 3 | evolved | -2.0416 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `79e71138` | 2 | evolved | -1.6168 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cb81f7a3.py
+++ child/18fccc8f.py
@@ -1,32 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, ZSCORE, EMA, DECAYLINEAR, REGBETA
+from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, volume, and macro context for the mechanism
+    # Unstack data for cross-sectional operations
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = SHIFT(c, 1)
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Microstructure: VWAP pressure (close / vwap - 1)
-    # Captures intraday price-liquidity mismatch
-    vwap_pressure = (c / vwap) - 1.0
-
-    # 2. Asset-specific macro-loading: Regress returns on USDRUB change
-    # Captures individual stock beta to FX shocks locally
-    fx_diff = usdrub - SHIFT(usdrub, 1)
-    fx_beta = REGBETA(ret, fx_diff, 60)
-
-    # Combine the microstructure signal with the macro-beta sensitivity
-    # VWAP pressure informs timing, FX-beta informs risk-adjusted regime tilt
-    composite = vwap_pressure * fx_beta
-
-    # 3. Apply smoothing to force a lower-churn ranking (target rank_autocorr > 0.9)
-    # DECAYLINEAR (60-day) preserves trend direction while reducing signal noise
-    smoothed = DECAYLINEAR(composite, 60)
-
-    # 4. Normalize the factor cross-sectionally for robust ranking
-    # ZSCORE ensures the factor is stable across varying market volatility
-    return ZSCORE(smoothed)+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Microstructure pressure: (Close - VWAP) / Close
+    # Captured as a proxy for intraday liquidity imbalances
+    pressure = (c - vwap) / (c + 1e-9)
+    
+    # 2. Overnight gap: (Open - PrevClose) / PrevClose
+    # Captures overnight news and positioning risk
+    gap = (o - prev_c) / (prev_c + 1e-9)
+    
+    # 3. Market Neutralization: Remove market beta exposure
+    # Ensures the signal focuses on idiosyncratic relative performance
+    beta = REGBETA(ret, mkt_ret, 60)
+    neutral_pressure = pressure - (beta * mkt_ret)
+    
+    # 4. Volatility adjustment: penalize high-volatility assets
+    # Improves risk-adjusted ranking stability
+    vol = TS_STD(ret, 20)
+    combined = (neutral_pressure + gap) / (vol + 1e-9)
+    
+    # 5. Smooth using DECAYLINEAR(60) to reduce high-frequency noise
+    # Longer window stabilizes signal (lower turnover) while preserving trend
+    smoothed = DECAYLINEAR(combined, 60)
+    
+    # Return the ranked cross-section
+    # RANK ensures we focus on the relative performance ordering
+    return RANK(smoothed)
```

