# Фактор `6c2bfa0b` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume base features for microstructure analysis
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Calculate a daily Parkinson-like volatility proxy (high-low range)
    # This captures structural volatility independent of raw return direction
    range_vol = np.abs(h - l) + 1e-9
    
    # Compute a liquidity-to-volatility ratio (Amihud-inspired signal)
    # High turnover relative to range indicates price-taking pressure
    illiquidity_proxy = v / range_vol
    
    # Calculate short-term price momentum to identify directional pressure
    # Using a 5-day window to focus on faster microstructure reactions
    price_chg = c - c.shift(5)
    
    # Combine liquidity-proxy with short-term price trend interaction
    # Interaction term: (v/vol) * sign(price_chg) highlights high-impact moves
    raw_signal = illiquidity_proxy * np.sign(price_chg)
    
    # Apply DECAYLINEAR smoothing (20-bar) to improve rank stability and reduce turnover
    # This combats the high-churn property of the previous OHLC factor
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Cross-sectional ZSCORE standardizes the signal, neutralizing cross-sectional outliers
    # This supports a consistent ranking for long-only book construction
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.5398 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.4209 | она же до штрафа за оборот |
| `rank_ic` | +0.0157 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9936 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1789 | RankICIR на окне допуска |
| `sharpe_val` | +0.4829 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5888 | Calmar там же |
| `mdd_val` | +0.4072 | максимальная просадка там же |
| `b2_sharpe` | +2.1977 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3435 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0332 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.5688 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9217 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9956 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid Exploration

**Parents:** exploit=`79e71138`; explore=`73af7c4d`; inspirations=`deddb5cc`, `1d320a8d`

## Why this mutation
I am replacing the complex OHLC-based logic with a liquidity-aware microstructure mechanism. By combining Amihud-inspired turnover-to-volatility ratios with a decay-linear smoothing filter, I address both the high-turnover rigidity and the saturation of the previous momentum-style signal.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][beneficial][medium]
- [new_mechanism][neutral][high]

## Concrete changes from the parent
1. **Implemented a microstructure-based signal using volume-to-volatility ratios and decay-linear smoothing.** — Replacing rigid OHLC boolean logic with a continuous liquidity-to-volatility metric captures price pressure effectively. Applying DECAYLINEAR (20-bar) stabilizes the signal, reducing turnover regularizer penalties.
2. **Integrated Amihud-style liquidity proxy using daily turnover and range-based volatility.** — Using high-low ranges (Parkinson-proxies) and turnover creates a robust, non-linear anomaly that diverges from saturated pure momentum styles.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6c2bfa0b` | 3 | evolved | -3.5398 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `79e71138` | 2 | evolved | -1.6168 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/79e71138.py
+++ child/6c2bfa0b.py
@@ -1,27 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, TS_MEAN, TS_STD, ZSCORE
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price and volume metrics
+    # Extract pricing and volume base features for microstructure analysis
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     v = panel['turnover'].unstack('secid')
     
-    # Calculate volume-weighted price change (liquidity-sensitive signal)
-    # Use 20-day horizon for consistency with trend discovery
-    price_diff = c - SHIFT(c, 20)
-    volume_weighted_momentum = v * price_diff
+    # Calculate a daily Parkinson-like volatility proxy (high-low range)
+    # This captures structural volatility independent of raw return direction
+    range_vol = np.abs(h - l) + 1e-9
     
-    # Calculate intraday return component (microstructure insight)
-    intraday_ret = (c - o) / o
+    # Compute a liquidity-to-volatility ratio (Amihud-inspired signal)
+    # High turnover relative to range indicates price-taking pressure
+    illiquidity_proxy = v / range_vol
     
-    # Combine signals: weight intraday activity against broader liquidity-momentum
-    combined_signal = volume_weighted_momentum + (intraday_ret * v * 0.5)
+    # Calculate short-term price momentum to identify directional pressure
+    # Using a 5-day window to focus on faster microstructure reactions
+    price_chg = c - c.shift(5)
     
-    # Normalize by trailing volatility to suppress high-variance assets (risk-reduction)
-    vol_scaled_signal = combined_signal / (TS_STD(combined_signal, 20) + 1e-9)
+    # Combine liquidity-proxy with short-term price trend interaction
+    # Interaction term: (v/vol) * sign(price_chg) highlights high-impact moves
+    raw_signal = illiquidity_proxy * np.sign(price_chg)
     
-    # Use cross-sectional ZSCORE to stabilize the ranking and reduce extreme value impact
-    return ZSCORE(vol_scaled_signal)+    # Apply DECAYLINEAR smoothing (20-bar) to improve rank stability and reduce turnover
+    # This combats the high-churn property of the previous OHLC factor
+    smoothed_signal = DECAYLINEAR(raw_signal, 20)
+    
+    # Cross-sectional ZSCORE standardizes the signal, neutralizing cross-sectional outliers
+    # This supports a consistent ranking for long-only book construction
+    return ZSCORE(smoothed_signal)
```

