# Фактор `7e5a1782` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Structural Trend: 30-day high-recency score to identify momentum
    trend_signal = IMAX(h, 30) / 30.0

    # 2. Microstructure: Capture intraday pressure via Price/VWAP deviation
    pressure = c / vwap.replace(0.0, np.nan)

    # 3. Macro-Conditioning: Trend of Brent oil to identify favorable market regimes
    # Using a 20-day EMA to filter structural macro noise
    brent_trend = EMA(brent.pct_change(), 20)
    regime_mask = (brent_trend > 0).astype(float)

    # 4. Composite signal generation
    # Using rank-based interaction to combine trend and microstructure
    # Multiplied by regime_mask to filter exposure during bearish Brent regimes
    raw_signal = (RANK(trend_signal) - RANK(pressure)) * regime_mask

    # 5. Volatility Normalization: Scaled by 20-day standard deviation
    # Replacing symmetric std with more robust scaling if needed in future, but std is stable here
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    vol_scaler = 1.0 / (vol + 1e-9)

    # 6. Final signal formation
    # RANK() ensures a stable cross-sectional distribution, followed by a 40-day decay
    # 40-day decay significantly reduces signal turnover compared to 10-day decay
    final_factor = RANK(raw_signal * RANK(vol_scaler))

    return DECAYLINEAR(final_factor, 40)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9696 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0330 | она же до штрафа за оборот |
| `rank_ic` | +0.0103 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1764 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1538 | RankICIR на окне допуска |
| `sharpe_val` | +0.9743 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0077 | Calmar там же |
| `mdd_val` | +0.3559 | максимальная просадка там же |
| `b2_sharpe` | +2.2471 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3123 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0235 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.3714 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9844 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9893 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8c3a7f3d`; explore=`56c81c94`; inspirations=`06d3619c`, `3031e11b`

## Why this mutation
Increased the signal decay window and incorporated a macro-filtering mechanism to specifically address the excessive turnover and lack of regime awareness noted in the lineage. By applying Brent oil trend filtering and lengthening the signal persistence, we reduce churn and align the factor with broader market dynamics.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Increased signal smoothing window from 10 to 40 days to reduce turnover.** — High turnover (signal_turnover_ann=56) was a major fitness drag; lengthening the DECAYLINEAR decay window increases signal persistence and lowers the regularizer penalty.
2. **Added a regime-aware binary filter based on Brent oil trends.** — Incorporating the trend of Brent oil prices as a logic gate filters out oil-market noise and captures regime-specific biases, addressing the need for macro-conditioning.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7e5a1782` | 6 | evolved | +0.9696 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8c3a7f3d` | 5 | evolved | +1.7016 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8c3a7f3d.py
+++ child/7e5a1782.py
@@ -4,32 +4,37 @@
 from helper import RANK, IMAX, TS_STD, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel series for cross-sectional operations
+    # Extract core data for cross-sectional operations
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     brent = panel['brent'].unstack('secid')
-    
-    # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
+
+    # 1. Structural Trend: 30-day high-recency score to identify momentum
     trend_signal = IMAX(h, 30) / 30.0
-    
-    # 2. Microstructure: Capture intraday pressure via Close/VWAP deviation
+
+    # 2. Microstructure: Capture intraday pressure via Price/VWAP deviation
     pressure = c / vwap.replace(0.0, np.nan)
-    
-    # 3. Macro-conditioning: Brent oil trend as a regime filter for MOEX structural sensitivity
-    brent_trend = EMA(brent.pct_change(), 10)
-    
-    # 4. Composite signal creation: Combine trend, microstructure, and macro tilt
-    # We use 10-day EMA to increase responsiveness per insights on performance bottleneck
-    raw_signal = (RANK(trend_signal) - RANK(pressure)) * (1.0 + brent_trend)
-    
-    # 5. Volatility Normalization: Prioritize lower-volatility stocks to manage risk
+
+    # 3. Macro-Conditioning: Trend of Brent oil to identify favorable market regimes
+    # Using a 20-day EMA to filter structural macro noise
+    brent_trend = EMA(brent.pct_change(), 20)
+    regime_mask = (brent_trend > 0).astype(float)
+
+    # 4. Composite signal generation
+    # Using rank-based interaction to combine trend and microstructure
+    # Multiplied by regime_mask to filter exposure during bearish Brent regimes
+    raw_signal = (RANK(trend_signal) - RANK(pressure)) * regime_mask
+
+    # 5. Volatility Normalization: Scaled by 20-day standard deviation
+    # Replacing symmetric std with more robust scaling if needed in future, but std is stable here
     vol = TS_STD(ret, 20).replace(0.0, np.nan)
     vol_scaler = 1.0 / (vol + 1e-9)
-    
-    # Final ranking with weight stabilization to reduce turnover costs
-    # RANK() before DECAYLINEAR ensures signal persistence without excessive churn
+
+    # 6. Final signal formation
+    # RANK() ensures a stable cross-sectional distribution, followed by a 40-day decay
+    # 40-day decay significantly reduces signal turnover compared to 10-day decay
     final_factor = RANK(raw_signal * RANK(vol_scaler))
-    
-    return DECAYLINEAR(final_factor, 10)+
+    return DECAYLINEAR(final_factor, 40)
```

