# Фактор `ed7e092a` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, REGBETA
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Momentum component: Smoothed slope of close over 30 bars
    # Use DECAYLINEAR to improve persistence and decrease turnover relative to EMA
    momentum = DECAYLINEAR(SLOPE_T(c, 30) / c, 20)
    
    # 2. VWAP pressure component: Relative deviation from VWAP
    # Represents intraday liquidity pressure, capturing structural anomalies
    vwap_pressure = (c / vwap) - 1.0
    
    # 3. Macro regime conditioning: Sensitivity to FX trends
    # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
    macro_tilt = TS_CORR(c, usdrub, 60)
    
    # 4. Microstructure: Amihud liquidity impact
    # Identifies stocks where price moves result from liquidity scarcity, providing a non-momentum signal
    amihud = (ret.abs() / (val + 1e-6)).rolling(30).median()
    
    # 5. Beta-neutralization
    # Standardizing alpha capture by removing market beta
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 6. Combine and Z-score for robust cross-sectional ordering
    # Normalized components to balance momentum, liquidity, and macro sensitivity
    combined = 0.4 * ZSCORE(momentum) + 0.2 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt) - 0.2 * ZSCORE(amihud)
    
    # Final ranked wide factor for execution
    return RANK(combined)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9204 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2220 | она же до штрафа за оборот |
| `rank_ic` | +0.0160 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8635 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0010 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1871 | RankICIR на окне допуска |
| `sharpe_val` | +0.5985 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7777 | Calmar там же |
| `mdd_val` | +0.3429 | максимальная просадка там же |
| `b2_sharpe` | +1.4709 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2588 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0858 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +120.6395 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8274 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9966 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1f604913`; explore=`000d9790`; inspirations=`64f9e0b9`, `fb42616f`

## Why this mutation
The factor's high turnover is addressed by replacing standard EMA with DECAYLINEAR smoothing for better persistence, and the style correlation is lowered by integrating a microstructure-based Amihud liquidity measure. These targeted changes align with the strategy of improving signal robustness without sacrificing the successful momentum-based core mechanism.

## Insights used
- Turnover is high (138.4) dragging on fitness. Increase EMA window (10) on momentum or use DECAYLINEAR for slower signals to reduce turnover cost (signal_turnover_ann).
- Style correlation (0.849) is high. The factor is dominated by momentum. Introduce microstructure inputs like Amihud liquidity or Corwin-Schultz spread to lower style_max_corr.
- Current signal relies on price-based metrics. Integrate volume-based metrics like abnormal volume (volume / EMA(volume, 60)) to capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Replaced simple exponential smoothing with DECAYLINEAR smoothing to enhance signal persistence.** — DECAYLINEAR assigns more weight to recent data while maintaining a longer memory tail than standard EMA, which effectively reduces churn and turnover-related costs.
2. **Integrated an Amihud-style liquidity impact measure as a new signal component.** — By incorporating a liquidity-based anomaly into the multi-factor ensemble, we diversify the signal away from pure momentum, directly addressing the high style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ed7e092a` | 13 | evolved | +0.9204 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1f604913` | 2 | evolved | +0.8375 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1f604913.py
+++ child/ed7e092a.py
@@ -1,6 +1,7 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE
+import numpy as np
+from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, REGBETA
 from seed_pools.ops import SLOPE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
@@ -8,10 +9,13 @@
     c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
     # 1. Momentum component: Smoothed slope of close over 30 bars
-    # Use EMA to reduce turnover and increase persistence compared to raw SLOPE_T
-    momentum = EMA(SLOPE_T(c, 30) / c, 10)
+    # Use DECAYLINEAR to improve persistence and decrease turnover relative to EMA
+    momentum = DECAYLINEAR(SLOPE_T(c, 30) / c, 20)
     
     # 2. VWAP pressure component: Relative deviation from VWAP
     # Represents intraday liquidity pressure, capturing structural anomalies
@@ -21,9 +25,18 @@
     # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
     macro_tilt = TS_CORR(c, usdrub, 60)
     
-    # 4. Combine and Z-score for robust cross-sectional ordering
-    # Weightings reflect a balance between momentum, liquidity, and macro sensitivity
-    combined = 0.5 * ZSCORE(momentum) + 0.3 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt)
+    # 4. Microstructure: Amihud liquidity impact
+    # Identifies stocks where price moves result from liquidity scarcity, providing a non-momentum signal
+    amihud = (ret.abs() / (val + 1e-6)).rolling(30).median()
     
-    # Return the ranked wide factor
-    return combined+    # 5. Beta-neutralization
+    # Standardizing alpha capture by removing market beta
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 6. Combine and Z-score for robust cross-sectional ordering
+    # Normalized components to balance momentum, liquidity, and macro sensitivity
+    combined = 0.4 * ZSCORE(momentum) + 0.2 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt) - 0.2 * ZSCORE(amihud)
+    
+    # Final ranked wide factor for execution
+    return RANK(combined)
```

