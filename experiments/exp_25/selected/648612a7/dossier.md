# Фактор `648612a7` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import IMAX, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity context
    # Use high price to build recency of extreme levels
    h = panel["high"].unstack("secid")
    # Use turnover as a proxy for liquidity conviction in trend formation
    v = panel["turnover"].unstack("secid")
    # Calculate raw returns for volatility scaling to manage signal risk
    r = panel["ret"].unstack("secid")
    
    # Calculate high-recency signal over a 60-bar window
    # IMAX60 provides the bar index of the maximum, normalized to [0, 1]
    recency = IMAX(h, 60) / 60
    
    # Condition the trend signal with relative turnover
    # Higher volume at high-water marks indicates stronger market consensus
    volume_weight = v / v.rolling(60).mean()
    signal = recency * volume_weight
    
    # Normalize by trailing 20-bar volatility to reduce signal sensitivity 
    # to high-variance assets that contribute to drawdown
    vol_scale = TS_STD(r, 20)
    refined_signal = signal / (vol_scale + 1e-9)
    
    # Apply cross-sectional ZSCORE to stabilize ranking and ensure 
    # liquidity-driven cross-sectional ordering
    return ZSCORE(refined_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.6980 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.4240 | она же до штрафа за оборот |
| `rank_ic` | +0.0189 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0365 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1954 | RankICIR на окне допуска |
| `sharpe_val` | +0.1882 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5025 | Calmar там же |
| `mdd_val` | +0.3252 | максимальная просадка там же |
| `b2_sharpe` | -0.4850 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0715 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0868 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +109.5977 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8289 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9932 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3a2d0cf8`; explore=`f7855849`; inspirations=`deddb5cc`, `79e71138`

## Why this mutation
This factor integrates volume-based microstructure friction with long-term trend consistency to address excessive churn and signal decay. By conditioning price momentum with relative turnover and normalizing via volatility, we create a more robust and persistent signal that bridges the gap between fast microstructure signals and slow trend-following.

## Insights used
- Current IMAX60 factor is highly persistent (autocorr 0.944), causing high turnover-related cost regularizer (0.085 subtracted). Reduce persistent signal bias by introducing faster-moving components or mean-reversion logic.
- IMAX60 captures trend recency but ignores price-volume interplay. Integrate volume data (e.g., turnover/value) to condition the high-water mark, creating a volume-weighted peak factor to improve selection_pnl.
- Positive RankIC (0.0158) but negative fitness suggest excessive churn or poor tail-risk management. Introduce volatility scaling (e.g., TS_STD) to dampen signals when market-residual returns are unstable.

## Concrete changes from the parent
1. **Introduced a volume-conditioned trend signal that combines price-level recency with relative turnover.** — By scaling the peak-recency by relative volume, we prioritize trends supported by conviction (liquidity), which helps filter out noise-driven price spikes and improves selection quality.
2. **Added dynamic volatility normalization using rolling standard deviation of returns.** — Normalizing the signal by trailing realized volatility suppresses erratic signals during high-variance regimes, effectively managing tail-risk and improving the risk-adjusted performance (Martin ratio).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `648612a7` | 2 | evolved | -2.6980 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3a2d0cf8` | 1 | seed | -1.4250 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3a2d0cf8.py
+++ child/648612a7.py
@@ -1,11 +1,30 @@
-"""Alpha158 IMAX60: position of the highest high inside the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+from helper import IMAX, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 60) / 60  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing and liquidity context
+    # Use high price to build recency of extreme levels
+    h = panel["high"].unstack("secid")
+    # Use turnover as a proxy for liquidity conviction in trend formation
+    v = panel["turnover"].unstack("secid")
+    # Calculate raw returns for volatility scaling to manage signal risk
+    r = panel["ret"].unstack("secid")
+    
+    # Calculate high-recency signal over a 60-bar window
+    # IMAX60 provides the bar index of the maximum, normalized to [0, 1]
+    recency = IMAX(h, 60) / 60
+    
+    # Condition the trend signal with relative turnover
+    # Higher volume at high-water marks indicates stronger market consensus
+    volume_weight = v / v.rolling(60).mean()
+    signal = recency * volume_weight
+    
+    # Normalize by trailing 20-bar volatility to reduce signal sensitivity 
+    # to high-variance assets that contribute to drawdown
+    vol_scale = TS_STD(r, 20)
+    refined_signal = signal / (vol_scale + 1e-9)
+    
+    # Apply cross-sectional ZSCORE to stabilize ranking and ensure 
+    # liquidity-driven cross-sectional ordering
+    return ZSCORE(refined_signal)
```

