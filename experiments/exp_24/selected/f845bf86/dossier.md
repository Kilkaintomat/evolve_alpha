# Фактор `f845bf86` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, SHIFT, RANK
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Price Pressure: Close to VWAP deviation captures short-term mean reversion
    pressure = (close / vwap) - 1
    
    # 2. Volatility Normalization: Parkinson range (High/Low) is more robust than std dev
    vol_norm = (high / low).rolling(20, min_periods=5).mean()
    
    # 3. Liquidity Anomaly: Incorporate turnover-to-volatility ratio (Amihud proxy)
    # This captures liquidity-beta risks where low-liquidity spikes predict reversals
    liq_risk = turnover / (vol_norm + 1e-9)
    
    # 4. Integrate components: Continous signal rather than binary volume gate
    # Signal intensity scales with price pressure and liquidity risk
    raw_signal = pressure * (1.0 / (liq_risk + 1e-9))
    
    # 5. Smoothing & Ranking: Reduce turnover to meet 10x target
    # DECAYLINEAR window 252 (half-life) enforces the recency-weight/slow-churn goal
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # Apply RANK to ensure cross-sectional stability and neutral output
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8308 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8663 | она же до штрафа за оборот |
| `rank_ic` | +0.0169 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4767 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1528 | RankICIR на окне допуска |
| `sharpe_val` | +0.3702 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5843 | Calmar там же |
| `mdd_val` | +0.3502 | максимальная просадка там же |
| `b2_sharpe` | -0.8721 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1384 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0687 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.1993 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9961 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9260 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a8311b1a`; explore=`eff44745`; inspirations=`26767fd3`, `3513d9ee`

## Why this mutation
I am combining the microstructure pressure from Parent 1 with a robust liquidity-beta anomaly and range-based volatility normalization. This addresses the high turnover and noise issues of the parent programs while introducing a liquidity-risk component to better capture idiosyncratic alpha.

## Insights used
- The current signal uses a binary volume filter (GREATER) which discards magnitude information.
- Factor autocorrelation is high (0.977) and signal turnover is 16.1, exceeding the 10x target.
- The library lacks exposure to liquidity-beta anomalies.

## Concrete changes from the parent
1. **Replaced binary volume filter with a continuous Amihud-style liquidity impact measure.** — Binary filters sacrifice signal magnitude; using a continuous turnover-to-volatility ratio provides a more nuanced signal that captures institutional liquidity exhaustion.
2. **Increased DECAYLINEAR window and enforced Parkinson range normalization.** — Decreasing signal turnover requires longer-memory smoothing, while range-based volatility (High-Low) is more robust than standard deviation, providing a stable cross-sectional denominator.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f845bf86` | 3 | evolved | +1.8308 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a8311b1a` | 2 | evolved | +1.3953 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a8311b1a.py
+++ child/f845bf86.py
@@ -1,22 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_SUM, DECAYLINEAR, SHIFT
+from helper import DECAYLINEAR, SHIFT, RANK
 from seed_pools.ops import GREATER
+
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary components as wide DataFrames
+    # Extract primitive components
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     volume = panel['volume'].unstack('secid')
-    # Calculate intraday price pressure (Close/VWAP - 1)
-    price_pressure = (close / vwap) - 1
-    # Calculate Parkinson range for volatility normalization (avoid div-by-zero)
-    vol_norm = 1.0 / ((high / low).rolling(window=5, min_periods=1).mean() + 1e-12)
-    # Compute daily volume change
-    v_delta = volume - SHIFT(volume, 1)
-    # Combine volume, price pressure, and volatility normalization
-    # GREATER(-v_delta, 0) captures volume-contraction events
-    raw_signal = GREATER(-v_delta, 0.0) * price_pressure * vol_norm
-    # Apply DECAYLINEAR over a 126-bar window to reduce turnover and focus on recency
-    return DECAYLINEAR(raw_signal, 126)+    turnover = panel['turnover'].unstack('secid')
+    
+    # 1. Price Pressure: Close to VWAP deviation captures short-term mean reversion
+    pressure = (close / vwap) - 1
+    
+    # 2. Volatility Normalization: Parkinson range (High/Low) is more robust than std dev
+    vol_norm = (high / low).rolling(20, min_periods=5).mean()
+    
+    # 3. Liquidity Anomaly: Incorporate turnover-to-volatility ratio (Amihud proxy)
+    # This captures liquidity-beta risks where low-liquidity spikes predict reversals
+    liq_risk = turnover / (vol_norm + 1e-9)
+    
+    # 4. Integrate components: Continous signal rather than binary volume gate
+    # Signal intensity scales with price pressure and liquidity risk
+    raw_signal = pressure * (1.0 / (liq_risk + 1e-9))
+    
+    # 5. Smoothing & Ranking: Reduce turnover to meet 10x target
+    # DECAYLINEAR window 252 (half-life) enforces the recency-weight/slow-churn goal
+    smoothed_signal = DECAYLINEAR(raw_signal, 252)
+    
+    # Apply RANK to ensure cross-sectional stability and neutral output
+    return RANK(smoothed_signal)
```

