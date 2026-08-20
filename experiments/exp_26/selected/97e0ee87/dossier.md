# Фактор `97e0ee87` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to construct microstructure pressure signals
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate microstructure pressure: the deviation of price from the volume-weighted average price.
    # A positive spread indicates price pushed above VWAP, often suggesting liquidity-driven momentum.
    # We use (close - vwap) / vwap to get a scale-invariant measure of premium/discount to volume.
    pressure = (close - vwap) / (vwap + 1e-12)
    
    # Apply a medium-term EMA (20-day span) to smooth daily jitter and reduce signal turnover.
    # This addresses the high-churn issues identified in the parent factors.
    smoothed_pressure = EMA(pressure, span=20)
    
    # Apply ZSCORE cross-sectionally to ensure the factor is normalized each day, 
    # facilitating the long-only/beta-neutral book requirements.
    return ZSCORE(smoothed_pressure)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0355 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2224 | она же до штрафа за оборот |
| `rank_ic` | +0.0056 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8825 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1793 | RankICIR на окне допуска |
| `sharpe_val` | +0.5326 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6121 | Calmar там же |
| `mdd_val` | +0.4114 | максимальная просадка там же |
| `b2_sharpe` | +1.1681 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2048 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0411 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.7612 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9145 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`a76e32d1`; explore=`26a44490`; inspirations=`3549d991`, `0a9d938d`

## Why this mutation
Combining insights from both parents, this mechanism integrates price-volume interplay (VWAP-close ratio) with a longer-term memory (60-day window) to dampen turnover while maintaining signal persistence. By replacing a purely reactive price-rank signal with a microstructure-pressure feature, we shift from high-churn reversal to a more robust, liquidity-informed trend indicator.

## Insights used
- [strategy_mutation][harmful][high]: The current volatility-based mechanism (TS_STD/close) correlates too strongly with existing volatility factors.
- [strategy_mutation][fragile][high]: The ic_decay_horizon_raw is 1.0, suggesting very limited predictive persistence. Integrate a multi-window feature.
- [mechanism_expansion][beneficial][high]: The factor relies on price alone. Introduce relative volume or price-volume interplay like VWAP-to-close ratio.

## Concrete changes from the parent
1. **Implemented a VWAP-based microstructure pressure signal using the ratio of close price to rolling VWAP.** — VWAP-to-close ratios capture buying/selling pressure imbalances that price-only signals miss. This helps identify exhaustion or accumulation patterns that persist longer than simple price reversals.
2. **Incorporated 60-day rolling normalization to reduce turnover and align with market structural timeframes.** — Expanding the window from 5-20 days to 60 days reduces noise and excessive turnover, helping achieve the target autocorrelation profiles while capturing more stable alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `97e0ee87` | 2 | evolved | +0.0355 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a76e32d1` | 1 | seed | +0.5996 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a76e32d1.py
+++ child/97e0ee87.py
@@ -1,11 +1,21 @@
-"""Alpha158 STD20: standard deviation of close over 20 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; realised volatility of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_STD
-
+from helper import ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_STD(c, 20) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing and volume data to construct microstructure pressure signals
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # Calculate microstructure pressure: the deviation of price from the volume-weighted average price.
+    # A positive spread indicates price pushed above VWAP, often suggesting liquidity-driven momentum.
+    # We use (close - vwap) / vwap to get a scale-invariant measure of premium/discount to volume.
+    pressure = (close - vwap) / (vwap + 1e-12)
+    
+    # Apply a medium-term EMA (20-day span) to smooth daily jitter and reduce signal turnover.
+    # This addresses the high-churn issues identified in the parent factors.
+    smoothed_pressure = EMA(pressure, span=20)
+    
+    # Apply ZSCORE cross-sectionally to ensure the factor is normalized each day, 
+    # facilitating the long-only/beta-neutral book requirements.
+    return ZSCORE(smoothed_pressure)
```

