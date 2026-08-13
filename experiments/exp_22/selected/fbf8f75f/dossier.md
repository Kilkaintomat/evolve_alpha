# Фактор `fbf8f75f` — эксперимент exp_22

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
from helper import RANK, TS_MEAN, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close to avoid dividend/split noise (improves robustness)
    adj_c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 60-day trend speed: price change over the window
    # Normalized by adj_close to ensure scale-invariance
    ret_trend = (adj_c - adj_c.shift(60)) / adj_c.shift(60)
    
    # Abnormal volume: current relative to 60-day trend
    # Captures institutional interest versus liquidity noise
    v_med = TS_MEAN(v, 60)
    abnormal_v = v / v_med.replace(0.0, np.nan)
    
    # Microstructure spread proxy: range normalized by price
    # High range/price indicates illiquidity/noise; we divide by this to penalize
    spread_proxy = (h - l) / adj_c
    avg_spread = EMA(spread_proxy, 60)
    
    # Combine: modulate trend by abnormal volume and penalize by spread
    # Using rank-based normalization per bar ensures cross-sectional stability
    signal = (ret_trend * abnormal_v) / (avg_spread + 1e-6)
    
    # Final cross-sectional rank and smoothing for turnover reduction
    # DECAYLINEAR(60) forces a longer-term informational focus
    factor = RANK(signal)
    return DECAYLINEAR(factor, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2541 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2796 | она же до штрафа за оборот |
| `rank_ic` | +0.0228 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5903 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2342 | RankICIR на окне допуска |
| `sharpe_val` | +0.8084 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1236 | Calmar там же |
| `mdd_val` | +0.2753 | максимальная просадка там же |
| `b2_sharpe` | +1.8668 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2871 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0763 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.1722 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9983 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8fefb0b8`; explore=`c021bc42`; inspirations=`d6dca84c`, `0cdffd80`

## Why this mutation
This factor combines a microstructure-based liquidity proxy with a longer-term trend-following mechanism to address the style crowding observed in the parent. By incorporating the Corwin-Schultz-like range ratio and abnormal volume normalization, it shifts the alpha mechanism towards liquidity and volatility inefficiency, targeting a more robust and persistent signal.

## Insights used
- Introduce volume-based anomalies: multiply the current trend by the ratio of current volume to 60-day median volume (abnormal volume) to modulate price signals by strength of conviction.
- Integrate microstructure measures: use Corwin-Schultz spread proxy (high/low variation) as a denominator for the momentum signal to penalize illiquid, noisy price trends.
- Replace raw close with adjusted price (adj_close) to handle dividend and split artifacts

## Concrete changes from the parent
1. **Implemented a liquidity-modulated momentum factor using abnormal volume and range-based spread normalization.** — Normalizing the trend signal by abnormal volume (current/median) and a range proxy (high-low/close) penalizes noise-driven price moves in illiquid names, effectively mitigating the style correlation issues in the parent.
2. **Shifted to a 60-day window and DECAYLINEAR smoothing for signal generation.** — Increasing the window and applying linear decay improves the information horizon and rank autocorrelation, reducing signal turnover and enhancing the turnover-penalized fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fbf8f75f` | 3 | evolved | +2.2541 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8fefb0b8` | 1 | seed | +2.0268 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8fefb0b8.py
+++ child/fbf8f75f.py
@@ -1,11 +1,34 @@
-"""Alpha158 BETA30: slope of close on the time ramp over 30 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+import numpy as np
+from helper import RANK, TS_MEAN, DECAYLINEAR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return SLOPE_T(c, 30) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Use adj_close to avoid dividend/split noise (improves robustness)
+    adj_c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    
+    # 60-day trend speed: price change over the window
+    # Normalized by adj_close to ensure scale-invariance
+    ret_trend = (adj_c - adj_c.shift(60)) / adj_c.shift(60)
+    
+    # Abnormal volume: current relative to 60-day trend
+    # Captures institutional interest versus liquidity noise
+    v_med = TS_MEAN(v, 60)
+    abnormal_v = v / v_med.replace(0.0, np.nan)
+    
+    # Microstructure spread proxy: range normalized by price
+    # High range/price indicates illiquidity/noise; we divide by this to penalize
+    spread_proxy = (h - l) / adj_c
+    avg_spread = EMA(spread_proxy, 60)
+    
+    # Combine: modulate trend by abnormal volume and penalize by spread
+    # Using rank-based normalization per bar ensures cross-sectional stability
+    signal = (ret_trend * abnormal_v) / (avg_spread + 1e-6)
+    
+    # Final cross-sectional rank and smoothing for turnover reduction
+    # DECAYLINEAR(60) forces a longer-term informational focus
+    factor = RANK(signal)
+    return DECAYLINEAR(factor, 60)
```

