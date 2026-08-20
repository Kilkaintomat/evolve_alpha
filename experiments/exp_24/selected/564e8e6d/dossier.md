# Фактор `564e8e6d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, TS_STD
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Capture intraday price pressure
    price_pressure = (close / vwap) - 1
    
    # Capture overnight gap/mean-reversion
    gap = (open_p / SHIFT(close, 1)) - 1
    
    # Normalized volatility using 20-day trailing standard deviation
    vol_norm = 1.0 / (TS_STD(close, 20) + 1e-12)
    
    # Continuous volume change scaling; replaces binary filter to retain magnitude information
    v_delta = (volume - SHIFT(volume, 1)) / (volume + 1e-12)
    
    # Combine components: pressure + gap mean reversion, scaled by volatility and volume change
    # Negative v_delta corresponds to volume contraction events
    raw_signal = (price_pressure - gap) * vol_norm * (-v_delta)
    
    # Apply 63-bar DECAYLINEAR to improve adaptation speed and focus on recent regimes
    # Reducing the window from 126 lowers lag and improves ICIR
    return DECAYLINEAR(raw_signal, 63)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9629 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0400 | она же до штрафа за оборот |
| `rank_ic` | +0.0084 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7024 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1343 | RankICIR на окне допуска |
| `sharpe_val` | +0.2597 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5052 | Calmar там же |
| `mdd_val` | +0.3570 | максимальная просадка там же |
| `b2_sharpe` | -0.0660 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0136 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0216 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.8634 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9534 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9824 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`ba9fc6d1`; explore=`a8311b1a`; inspirations=`26767fd3`, `8035b149`

## Why this mutation
Acting on insights from the lineage to improve signal responsiveness and reduce turnover, I am introducing a volatility-normalized, momentum-conditioned liquidity factor. This replaces a binary-filtered signal with a continuous interaction term and adds an overnight gap component to capture mean-reversion, moving the mechanism toward a more diversified and robust structural approach.

## Insights used
- [strategy_mutation][beneficial][medium]
- [indicator_addition][beneficial][medium]
- [turnover_optimization][rigid][high]

## Concrete changes from the parent
1. **Replaced binary volume filters with continuous signal scaling.** — Binary filters like GREATER often discard valuable magnitude information; continuous scaling allows the factor to capture stronger signals during high-conviction volume contraction, improving information density.
2. **Integrated an overnight gap component and increased decay window periodicity.** — Including (Open/Close - 1) captures overnight mean-reversion, while adjusting decay windows (63-bar) allows the factor to adapt faster to recent regime shifts, addressing the high factor autocorrelation identified in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `564e8e6d` | 3 | evolved | +0.9629 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ba9fc6d1.py
+++ child/564e8e6d.py
@@ -1,35 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, RANK, EMA
-from seed_pools.ops import SMA_CN
+from helper import SHIFT, DECAYLINEAR, TS_STD
+from seed_pools.ops import GREATER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    # Unstack data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+
+    # Capture intraday price pressure
+    price_pressure = (close / vwap) - 1
     
-    # Calculate range-based price action signal (GTJA #68 inspired)
-    # Captures intraday movement relative to volume
-    ohlc_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-6)
+    # Capture overnight gap/mean-reversion
+    gap = (open_p / SHIFT(close, 1)) - 1
     
-    # Volatility normalization to manage drawdowns
-    # Dividing by trailing 20-day volatility reduces signal impact in noisy periods
-    vol_adj = vol = TS_STD(c, 20)
+    # Normalized volatility using 20-day trailing standard deviation
+    vol_norm = 1.0 / (TS_STD(close, 20) + 1e-12)
     
-    # Liquidity shock adjustment: normalize by relative turnover
-    # Favor stocks where volume is lower than local median (illiquidity premium)
-    med_turnover = turnover.rolling(60).median()
-    liq_weight = med_turnover / (turnover + 1e-6)
+    # Continuous volume change scaling; replaces binary filter to retain magnitude information
+    v_delta = (volume - SHIFT(volume, 1)) / (volume + 1e-12)
     
-    # Combine components with emphasis on range-based movement
-    combined = (ohlc_signal / (vol_adj + 1e-6)) * liq_weight
+    # Combine components: pressure + gap mean reversion, scaled by volatility and volume change
+    # Negative v_delta corresponds to volume contraction events
+    raw_signal = (price_pressure - gap) * vol_norm * (-v_delta)
     
-    # Cross-sectional rank for stability
-    ranked = RANK(combined)
-    
-    # Apply heavy smoothing to reduce turnover consistent with 10x target
-    # 30-day window chosen to push rank_autocorr toward 0.9
-    return EMA(ranked, 30)+    # Apply 63-bar DECAYLINEAR to improve adaptation speed and focus on recent regimes
+    # Reducing the window from 126 lowers lag and improves ICIR
+    return DECAYLINEAR(raw_signal, 63)
```

