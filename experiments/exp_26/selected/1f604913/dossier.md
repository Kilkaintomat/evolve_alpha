# Фактор `1f604913` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Momentum component: Smoothed slope of close over 30 bars
    # Use EMA to reduce turnover and increase persistence compared to raw SLOPE_T
    momentum = EMA(SLOPE_T(c, 30) / c, 10)
    
    # 2. VWAP pressure component: Relative deviation from VWAP
    # Represents intraday liquidity pressure, capturing structural anomalies
    vwap_pressure = (c / vwap) - 1.0
    
    # 3. Macro regime conditioning: Sensitivity to FX trends
    # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
    macro_tilt = TS_CORR(c, usdrub, 60)
    
    # 4. Combine and Z-score for robust cross-sectional ordering
    # Weightings reflect a balance between momentum, liquidity, and macro sensitivity
    combined = 0.5 * ZSCORE(momentum) + 0.3 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt)
    
    # Return the ranked wide factor
    return combined
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8375 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1834 | она же до штрафа за оборот |
| `rank_ic` | +0.0135 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8511 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0134 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1863 | RankICIR на окне допуска |
| `sharpe_val` | +0.9508 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1104 | Calmar там же |
| `mdd_val` | +0.3317 | максимальная просадка там же |
| `b2_sharpe` | +1.6657 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2987 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0750 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +138.3566 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7646 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`55476013`; explore=`2b547bd7`; inspirations=`ac2d905b`, `f9df3cc0`

## Why this mutation
I combine the strong, persistent momentum mechanism from Parent 1 with the liquidity-sensitive, low-correlation structural logic identified in Parent 2. By introducing a VWAP-based pressure component and a regime-switching conditioning factor using USDRUB, I aim to break the momentum-clone correlation and improve information decay horizons.

## Insights used
- strategy_mutation
- turnover_tuning
- mechanism_expansion
- information_decay

## Concrete changes from the parent
1. **Integration of a cross-sectional liquidity-sensitive VWAP pressure indicator and a macro-regime conditioning factor.** — Adding (close / vwap - 1) captures intraday liquidity pressure, which is distinct from price momentum. Conditioning this by USDRUB trends helps capture macro-regime sensitivity, moving the factor away from pure price-slope reliance.
2. **Smoothed price-slope signal using EMA for persistence.** — Applying an EMA to the price slope reduces the high turnover (26.1) observed in the momentum parent, improving the signal-to-noise ratio and stabilizing the rank autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1f604913` | 2 | evolved | +0.8375 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/55476013.py
+++ child/1f604913.py
@@ -1,11 +1,29 @@
-"""Alpha158 BETA30: slope of close on the time ramp over 30 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
+from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE
 from seed_pools.ops import SLOPE_T
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return SLOPE_T(c, 30) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract basic price and liquidity data
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    
+    # 1. Momentum component: Smoothed slope of close over 30 bars
+    # Use EMA to reduce turnover and increase persistence compared to raw SLOPE_T
+    momentum = EMA(SLOPE_T(c, 30) / c, 10)
+    
+    # 2. VWAP pressure component: Relative deviation from VWAP
+    # Represents intraday liquidity pressure, capturing structural anomalies
+    vwap_pressure = (c / vwap) - 1.0
+    
+    # 3. Macro regime conditioning: Sensitivity to FX trends
+    # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
+    macro_tilt = TS_CORR(c, usdrub, 60)
+    
+    # 4. Combine and Z-score for robust cross-sectional ordering
+    # Weightings reflect a balance between momentum, liquidity, and macro sensitivity
+    combined = 0.5 * ZSCORE(momentum) + 0.3 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt)
+    
+    # Return the ranked wide factor
+    return combined
```

