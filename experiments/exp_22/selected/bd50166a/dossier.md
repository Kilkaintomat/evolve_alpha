# Фактор `bd50166a` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure friction proxy: Corwin-Schultz variant using 20-day median
    # High values indicate wider spreads/liquidity risk
    spread = (h / lo).rolling(window=20, min_periods=10).median()
    
    # 2. Abnormal volume: Z-score of log volume to normalize shocks
    log_vol = np.log(val + 1.0)
    abnormal_vol = ZSCORE(log_vol)
    
    # 3. Volatility scaling factor to reduce over-betting on high-volatility names
    ret = c.pct_change(fill_method=None)
    vol = TS_STD(ret, 20)
    
    # Combine features: spread (friction) and vol-scaled abnormal volume
    # We inverse spread because higher frictions often signal mean-reversion
    raw_signal = RANK(1.0 / (spread + 1e-9)) * RANK(abnormal_vol)
    
    # Normalize by volatility to prioritize lower-risk alpha sources
    vol_scaled_signal = raw_signal / (vol + 1e-9)
    
    # 4. Apply 20-bar EMA to reduce signal turnover and improve RankICIR
    # This balances responsiveness with the need for low annual turnover
    final_factor = EMA(vol_scaled_signal, 20)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7340 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7639 | она же до штрафа за оборот |
| `rank_ic` | +0.0176 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1158 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2325 | RankICIR на окне допуска |
| `sharpe_val` | +0.5150 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8973 | Calmar там же |
| `mdd_val` | +0.2544 | максимальная просадка там же |
| `b2_sharpe` | -0.3377 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0703 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1008 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.9442 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9981 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5fa1a6c`; explore=`e6a2a78b`; inspirations=`b835550b`, `90e9050d`

## Why this mutation
This mutation transitions from a slow-moving price-channel factor to a hybrid microstructure-liquidity signal. By incorporating a volatility-normalized Z-score of volume and a longer-window spread proxy, we aim to reduce the excessive signal turnover identified in the lineage while maintaining the diversity benefits of a liquidity-focused mechanism.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated a Z-score normalized volume shock measure and a 20-day spread proxy to replace the single-feature IMAX(60) approach.** — Moving from a single-asset price feature to a cross-sectional liquidity-interaction feature reduces style correlation with simple momentum and captures microstructure frictions that are less crowded.
2. **Increased signal smoothing to a 20-bar EMA and incorporated volatility-scaling (1/TS_STD).** — This directly addresses the high signal churn (autocorr 0.944) and the sensitivity to high-volatility, low-quality stocks, improving the RankICIR and turnover profile.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bd50166a` | 4 | evolved | +1.7340 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5fa1a6c.py
+++ child/bd50166a.py
@@ -1,11 +1,36 @@
-"""Alpha158 IMAX60: position of the highest high inside the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+import numpy as np
+from helper import RANK, TS_MAX, TS_MIN, EMA, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 60) / 60  # итоговый признак Alpha158 (wide begin x secid)+    # Extract core inputs
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    
+    # 1. Microstructure friction proxy: Corwin-Schultz variant using 20-day median
+    # High values indicate wider spreads/liquidity risk
+    spread = (h / lo).rolling(window=20, min_periods=10).median()
+    
+    # 2. Abnormal volume: Z-score of log volume to normalize shocks
+    log_vol = np.log(val + 1.0)
+    abnormal_vol = ZSCORE(log_vol)
+    
+    # 3. Volatility scaling factor to reduce over-betting on high-volatility names
+    ret = c.pct_change(fill_method=None)
+    vol = TS_STD(ret, 20)
+    
+    # Combine features: spread (friction) and vol-scaled abnormal volume
+    # We inverse spread because higher frictions often signal mean-reversion
+    raw_signal = RANK(1.0 / (spread + 1e-9)) * RANK(abnormal_vol)
+    
+    # Normalize by volatility to prioritize lower-risk alpha sources
+    vol_scaled_signal = raw_signal / (vol + 1e-9)
+    
+    # 4. Apply 20-bar EMA to reduce signal turnover and improve RankICIR
+    # This balances responsiveness with the need for low annual turnover
+    final_factor = EMA(vol_scaled_signal, 20)
+    
+    return final_factor
```

