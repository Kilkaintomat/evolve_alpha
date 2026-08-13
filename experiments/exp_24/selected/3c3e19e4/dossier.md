# Фактор `3c3e19e4` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Abnormal volume: volume relative to its 60-day average
    # Captures liquidity spikes that often signal institutional participation or exhaustion
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 2. Price-Volume interplay: Correlation between returns and volume over 60 days
    # A persistent correlation between price and volume indicates flow-driven trends
    pv_corr = TS_CORR(RANK(ret), RANK(v), 60)
    
    # 3. Volatility normalization: adjust signals by their own trailing volatility
    # Normalizing by 20-day standard deviation acts as a risk-parity guard on signal weight
    vol_norm = TS_STD(ret, 20) + 1e-9
    
    # Combine microstructure signals
    # Abnormal volume provides the pressure, PV correlation indicates direction
    # We divide by vol_norm to dampen signals during high-volatility, low-quality regimes
    raw_signal = (RANK(abnormal_vol) * pv_corr) / vol_norm
    
    # 4. Smoothing: EMA(30) to reduce turnover and align with 252-day recency requirements
    # This stabilizes the rank order and reduces the turnover regularizer penalty
    smoothed_signal = EMA(raw_signal, 30)
    
    # Return the cross-sectional rank for market-neutral, long-only books
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2283 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2637 | она же до штрафа за оборот |
| `rank_ic` | +0.0082 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1632 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1864 | RankICIR на окне допуска |
| `sharpe_val` | +0.2911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5109 | Calmar там же |
| `mdd_val` | +0.3652 | максимальная просадка там же |
| `b2_sharpe` | +0.4510 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0524 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0505 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.1716 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9962 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`199b06df`; explore=`1b982cbd`; inspirations=`62849368`, `d74daba3`

## Why this mutation
This mechanism combines abnormal volume analysis with price-volume correlation to capture microstructure friction while incorporating a decay-weighted volatility normalization to address poor drawdown management. By shifting away from raw range oscillators towards volume-based liquidity pressure, we aim to reduce style crowding and improve signal persistence.

## Insights used
- The factor has high style correlation (0.836) with canonical anchors. Mutation should move away from raw price-range oscillators toward volume-price interplay or macro-conditioned tilts to reduce style crowding and improve unique information content.
- The factor shows a Martin ratio of -1.945, indicating poor drawdown management. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to normalize signal intensity during high-volatility regimes.
- The mechanism relies on basic stochastic oscillator logic. Replace with a volume-conditioned reversal metric, such as using (1 - rank(volume)) * returns, to capture microstructure liquidity friction.

## Concrete changes from the parent
1. **Integrated abnormal volume defined as the ratio of volume to its rolling 60-day mean to capture liquidity pressure.** — Abnormal volume acts as a proxy for liquidity shocks, which often precede reversal in the MOEX environment, providing a more robust signal than raw price levels.
2. **Implemented volatility normalization by dividing returns by a 20-day rolling standard deviation of daily returns.** — Normalizing signal intensity by local volatility prevents the factor from over-allocating during high-volatility regimes, directly addressing the negative Martin ratio of the parent strategy.
3. **Shifted from a 9-day range oscillator to a 60-day volume-price correlation structure with EMA(30) smoothing.** — Expanding the window and introducing volume interactions reduces style crowding and lowers turnover, aligning with the goal of improving unique information and reducing execution costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3c3e19e4` | 4 | evolved | +1.2283 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `199b06df` | 1 | seed | +2.2759 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/199b06df.py
+++ child/3c3e19e4.py
@@ -1,14 +1,35 @@
-"""GTJA #57: Guotai-Junan Alpha191 factor. Data: c l h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import RANK, TS_CORR, EMA, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1)+    # Unstack data for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # 1. Abnormal volume: volume relative to its 60-day average
+    # Captures liquidity spikes that often signal institutional participation or exhaustion
+    avg_vol = TS_MEAN(v, 60)
+    abnormal_vol = v / (avg_vol + 1e-9)
+    
+    # 2. Price-Volume interplay: Correlation between returns and volume over 60 days
+    # A persistent correlation between price and volume indicates flow-driven trends
+    pv_corr = TS_CORR(RANK(ret), RANK(v), 60)
+    
+    # 3. Volatility normalization: adjust signals by their own trailing volatility
+    # Normalizing by 20-day standard deviation acts as a risk-parity guard on signal weight
+    vol_norm = TS_STD(ret, 20) + 1e-9
+    
+    # Combine microstructure signals
+    # Abnormal volume provides the pressure, PV correlation indicates direction
+    # We divide by vol_norm to dampen signals during high-volatility, low-quality regimes
+    raw_signal = (RANK(abnormal_vol) * pv_corr) / vol_norm
+    
+    # 4. Smoothing: EMA(30) to reduce turnover and align with 252-day recency requirements
+    # This stabilizes the rank order and reduces the turnover regularizer penalty
+    smoothed_signal = EMA(raw_signal, 30)
+    
+    # Return the cross-sectional rank for market-neutral, long-only books
+    return RANK(smoothed_signal)
```

