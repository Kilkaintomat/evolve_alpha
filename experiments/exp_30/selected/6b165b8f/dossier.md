# Фактор `6b165b8f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data into wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    adv20 = TS_MEAN(vol, 20) # 20-bar rolling average volume
    
    # Feature 1: Liquidity-weighted price deviation (VWAP vs Close)
    # This measures intraday pressure; stocks deviating from VWAP often mean-revert
    price_pressure = (vwap - close) / close
    
    # Feature 2: Relative trading activity (Volume / ADV)
    # High volume relative to the 20-bar average often signals exhaustion
    activity = vol / adv20
    
    # Combine into a composite signal
    # We use ZSCORE to ensure a continuous cross-sectional distribution, aiding ranking stability
    # Multiplying by activity helps filter for higher-conviction moves
    raw_signal = ZSCORE(price_pressure * activity)
    
    # Apply EMA smoothing to reduce rank-autocorrelation (turnover penalty)
    # Alpha 0.2 provides a 10-bar effective decay, dampening signal noise
    smoothed_factor = EMA(raw_signal, span=10)
    
    return smoothed_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.1167 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8559 | она же до штрафа за оборот |
| `rank_ic` | +0.0086 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.9453 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1095 | RankICIR на окне допуска |
| `sharpe_val` | -0.4274 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2323 | Calmar там же |
| `mdd_val` | +0.4949 | максимальная просадка там же |
| `b2_sharpe` | -3.7379 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7031 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0047 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +789.0446 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8570 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`0e908435`; inspirations=`f409f5c4`, `130b06e1`

## Why this mutation
I addressed the turnover bottleneck by replacing the binary logic with a continuous ZSCORE-based gradient and smoothed the signal using a 10-bar EMA to improve rank autocorrelation. I incorporated intraday VWAP-to-close deviation to capture microstructure mean-reversion, reducing the reliance on pure price momentum and improving beta-neutrality.

## Insights used
- turnover_reduction
- mechanism_design
- new_mechanism

## Concrete changes from the parent
1. **Replaced binary logic with a continuous ZSCORE-normalized difference between price-volume components and applied EMA smoothing.** — Binary logic creates high-frequency churn and lacks cross-sectional nuance. A continuous ZSCORE provides a gradient that stabilizes rankings, while EMA smoothing reduces the high turnover penalty observed in the parent.
2. **Incorporated a VWAP-to-close relative deviation feature.** — This microstructure feature captures intraday price pressure and mean-reversion, which is more robust to regime shifts than simple price-gap momentum and diversifies the style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6b165b8f` | 2 | evolved | -1.1167 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `82579af3` | 1 | seed | +0.0488 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/82579af3.py
+++ child/6b165b8f.py
@@ -1,13 +1,29 @@
-"""GTJA #187: Guotai-Junan Alpha191 factor. Data: o h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import TS_MEAN, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    return TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)+    # Extract core price and volume data into wide format
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    adv20 = TS_MEAN(vol, 20) # 20-bar rolling average volume
+    
+    # Feature 1: Liquidity-weighted price deviation (VWAP vs Close)
+    # This measures intraday pressure; stocks deviating from VWAP often mean-revert
+    price_pressure = (vwap - close) / close
+    
+    # Feature 2: Relative trading activity (Volume / ADV)
+    # High volume relative to the 20-bar average often signals exhaustion
+    activity = vol / adv20
+    
+    # Combine into a composite signal
+    # We use ZSCORE to ensure a continuous cross-sectional distribution, aiding ranking stability
+    # Multiplying by activity helps filter for higher-conviction moves
+    raw_signal = ZSCORE(price_pressure * activity)
+    
+    # Apply EMA smoothing to reduce rank-autocorrelation (turnover penalty)
+    # Alpha 0.2 provides a 10-bar effective decay, dampening signal noise
+    smoothed_factor = EMA(raw_signal, span=10)
+    
+    return smoothed_factor
```

