# Фактор `b1762829` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Liquidity-conditioned microstructure pressure
    # Calculate pressure as Close-VWAP divergence, scaled by a proxy for illiquidity (median absolute return / value)
    # This ensures that pressure is interpreted differently in liquid vs illiquid regimes
    illiquidity_proxy = (ret.abs() / (val + 1e-9)).rolling(60).median()
    pressure = (c - vw) / (c + 1e-9)
    liquidity_adj_pressure = pressure / (illiquidity_proxy + 1e-9)
    
    # 2. Volatility-scaled gap reversal
    # Capture overnight gap and scale by inverse volatility to prioritize stable regimes
    gap = (o / SHIFT(c, 1)) - 1
    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-9)
    gap_signal = gap * vol_scaler
    
    # 3. Composite mechanism generation
    # Combine the microstructure signal with the volatility-scaled gap signal
    # Use EMA(60) for both to satisfy signal_turnover_ann constraints and persist information
    raw_signal = (EMA(gap_signal * EMA(vol, 40), 60) - EMA(liquidity_adj_pressure, 60))
    
    # 4. Final normalization
    # Single final ZSCORE preserves conviction magnitude and ensures stability for B2 projection
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2332 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3215 | она же до штрафа за оборот |
| `rank_ic` | -0.0061 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.4186 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1610 | RankICIR на окне допуска |
| `sharpe_val` | +0.0780 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3206 | Calmar там же |
| `mdd_val` | +0.4082 | максимальная просадка там же |
| `b2_sharpe` | -0.2218 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0380 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0302 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.3325 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9764 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc20d929`; explore=`b641fbef`; inspirations=`3c92e39f`, `3fedaf29`

## Why this mutation
I integrated liquidity-conditioned microstructure pressure to address the signal-to-noise ratio in volume-weighted trends, while simplifying the ZSCORE pipeline to preserve amplitude. By balancing the gap-reversal logic with a volatility-weighted conviction component, the mechanism becomes more robust to regime-driven volatility shifts.

## Insights used
- mechanism_expansion
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Integrated liquidity-conditioned microstructure pressure by scaling Close-VWAP pressure against a rolling median of Amihud-style illiquidity (abs(ret)/vol).** — Standard volume-weighted price pressure is prone to noise; conditioning on liquidity ensures the factor focuses on regimes where price movement genuinely reflects supply-demand imbalances, stabilizing rank IC.
2. **Simplified normalization by replacing component-wise ZSCORE with a single final cross-sectional ZSCORE.** — Multiple ZSCORE transformations often truncate signal distribution and suppress magnitude information; consolidating the normalization preserves information about conviction strength.
3. **Added a volatility-scaled gap-reversal signal (gap * volatility_scaler).** — Overnight gaps often signal mean reversion; scaling by the inverse of recent volatility dynamically adjusts the signal's sensitivity to regime-based risk, enhancing overall performance in beta-neutral books.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b1762829` | 9 | evolved | +0.2332 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fc20d929` | 4 | evolved | +0.6619 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5631406f` | 3 | evolved | +0.1299 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fc20d929.py
+++ child/b1762829.py
@@ -1,37 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_STD, ZSCORE, CORR, EMA, TS_RANK
+from helper import EMA, ZSCORE, SHIFT, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction: unstacking to wide format for vectorized operations
-    c = panel['adj_close'].unstack('secid')
+    # Unstack base data for vectorized cross-sectional operations
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c_prev = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # 1. Decomposition of price action into overnight and intraday components
-    # Preserves distinct microstructural information inherent in gaps vs trading day movement
-    gap = np.log(o / c_prev)
-    intraday = np.log(c / o)
+    # 1. Liquidity-conditioned microstructure pressure
+    # Calculate pressure as Close-VWAP divergence, scaled by a proxy for illiquidity (median absolute return / value)
+    # This ensures that pressure is interpreted differently in liquid vs illiquid regimes
+    illiquidity_proxy = (ret.abs() / (val + 1e-9)).rolling(60).median()
+    pressure = (c - vw) / (c + 1e-9)
+    liquidity_adj_pressure = pressure / (illiquidity_proxy + 1e-9)
     
-    # 2. Microstructure Conviction: rolling 60-day volume-return correlation
-    # Using 60-day window to align with universe filter liquidity metrics
-    ret = c / c_prev - 1.0
-    conviction = CORR(ret, v, 60)
+    # 2. Volatility-scaled gap reversal
+    # Capture overnight gap and scale by inverse volatility to prioritize stable regimes
+    gap = (o / SHIFT(c, 1)) - 1
+    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-9)
+    gap_signal = gap * vol_scaler
     
-    # 3. Robust Volatility Normalization
-    # Use rank-based scaling on 60-day trailing volatility to suppress noisy outliers
-    vol_damp = TS_RANK(TS_STD(ret, 60), 60)
+    # 3. Composite mechanism generation
+    # Combine the microstructure signal with the volatility-scaled gap signal
+    # Use EMA(60) for both to satisfy signal_turnover_ann constraints and persist information
+    raw_signal = (EMA(gap_signal * EMA(vol, 40), 60) - EMA(liquidity_adj_pressure, 60))
     
-    # 4. Composite Mechanism with decoupled weights
-    # Assign differential importance to overnight gaps and intraday trends
-    # Applying EMA(60) for long-term trend persistence to reduce rank churn
-    trend = EMA(0.4 * gap + 0.6 * intraday, 60)
-    
-    # Combine conviction with stabilized trends
-    # Adding a small constant to volume correlation for numerical stability
-    combined = (trend * conviction) / (vol_damp + 0.1)
-    
-    # Return ZSCORE to standardize the cross-sectional ranking relative to current pool
-    return ZSCORE(combined)+    # 4. Final normalization
+    # Single final ZSCORE preserves conviction magnitude and ensures stability for B2 projection
+    return ZSCORE(raw_signal)
```

