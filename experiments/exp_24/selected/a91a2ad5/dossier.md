# Фактор `a91a2ad5` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Raw data extraction for intraday microstructure calculations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Capture intraday mean-reversion signal
    # Using relative position in high-low range (0 to 1)
    range_val = h - lo
    range_val = range_val.replace(0, np.nan).fillna(method='ffill')
    rel_pos = (c - lo) / range_val

    # 2. Parkinson volatility for risk-normalization
    # Captures intraday range volatility which is more robust than close-to-close std
    parkinson_vol = (np.log(h) - np.log(lo))**2
    vol_smooth = EMA(parkinson_vol, 20)

    # 3. Create microstructure signal pressure
    # Subtracting the mean relative position captures deviation from the intraday norm
    signal = (rel_pos - 0.5) / (vol_smooth + 1e-6)

    # 4. Integrate liquidity conditioning
    # Higher turnover indicates more liquid assets, which tend to have more stable microstructure
    liq_factor = EMA(turnover, 60)
    refined_signal = signal * liq_factor

    # 5. Temporal smoothing to reduce turnover
    # Using a 60-day DECAYLINEAR to ensure long-term stability and reduce transaction costs
    final_signal = DECAYLINEAR(refined_signal, 60)

    # Return cross-sectional rank
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1277 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2183 | она же до штрафа за оборот |
| `rank_ic` | +0.0195 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8440 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3191 | RankICIR на окне допуска |
| `sharpe_val` | +1.2943 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4179 | Calmar там же |
| `mdd_val` | +0.3084 | максимальная просадка там же |
| `b2_sharpe` | +1.3258 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2227 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0794 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.2409 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9753 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9877 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`64e7c772`; explore=`e40cbfe2`; inspirations=`4a9668af`, `86cd254a`

## Why this mutation
I am combining the microstructure-based pressure signal from the parent with a new liquidity-conditioning mechanism to improve risk-adjusted returns and lower style correlation. By incorporating a volatility-range normalization and smoothing, I expect to reduce signal turnover and stabilize the rank-based alpha.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- The factor lacks liquidity conditioning. Incorporate a turnover-to-ADV ratio or Amihud liquidity measure as a multiplier to the signal to bias ranks toward more tradable assets.
- The factor relies on raw high/low. Switch to relative price levels (e.g., (close - low) / (high - low)) to capture intraday mean reversion more effectively than the raw range.

## Concrete changes from the parent
1. **Introduced liquidity-weighting by multiplying the raw signal by a smoothed turnover ratio.** — This biases the ranking toward more liquid stocks with stable trading activity, which helps reduce impact costs and improves execution in the long-only book.
2. **Replaced raw range-based signal with a relative price position (close status in range) normalized by Parkinson volatility.** — Using relative price levels within the daily range captures mean-reversion signals more effectively than raw differences, while Parkinson volatility normalization improves drawdown management compared to standard deviation.
3. **Increased signal smoothing window and applied a stronger decay function.** — This addresses the high turnover reported in historical metrics by slowing the frequency of rank updates, lowering the turnover regularizer hit.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a91a2ad5` | 3 | evolved | +2.1277 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/64e7c772.py
+++ child/a91a2ad5.py
@@ -1,14 +1,39 @@
-"""GTJA #68: Guotai-Junan Alpha191 factor. Data: h l v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import RANK, TS_MAX, TS_MIN, DECAYLINEAR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return SMA_CN(((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / v, 15, 2)+    # Raw data extraction for intraday microstructure calculations
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Capture intraday mean-reversion signal
+    # Using relative position in high-low range (0 to 1)
+    range_val = h - lo
+    range_val = range_val.replace(0, np.nan).fillna(method='ffill')
+    rel_pos = (c - lo) / range_val
+
+    # 2. Parkinson volatility for risk-normalization
+    # Captures intraday range volatility which is more robust than close-to-close std
+    parkinson_vol = (np.log(h) - np.log(lo))**2
+    vol_smooth = EMA(parkinson_vol, 20)
+
+    # 3. Create microstructure signal pressure
+    # Subtracting the mean relative position captures deviation from the intraday norm
+    signal = (rel_pos - 0.5) / (vol_smooth + 1e-6)
+
+    # 4. Integrate liquidity conditioning
+    # Higher turnover indicates more liquid assets, which tend to have more stable microstructure
+    liq_factor = EMA(turnover, 60)
+    refined_signal = signal * liq_factor
+
+    # 5. Temporal smoothing to reduce turnover
+    # Using a 60-day DECAYLINEAR to ensure long-term stability and reduce transaction costs
+    final_signal = DECAYLINEAR(refined_signal, 60)
+
+    # Return cross-sectional rank
+    return RANK(final_signal)
```

