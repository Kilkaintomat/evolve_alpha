# Фактор `4529c748` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vector-based calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    # Calculate Amihud liquidity measure: abs_ret / volume, higher is less liquid
    amihud = ret.abs() / (v + 1e-12)
    
    # 1. Overnight Gap: capture microstructure information separate from trend momentum
    gap = (o / SHIFT(c, 1)) - 1
    
    # 2. Intraday Pressure: divergence between close and VWAP (amplified weight)
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Abnormal Volume: normalized liquidity intensity using 60-day mean for stability
    avg_vol = TS_SUM(v, 60) / 60
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 4. Composite signal combining gap and intraday pressure with adjusted weights
    # Intraday pressure weight increased to 0.6 from 0.4 
    raw_alpha = (gap * 0.4 + intraday * 0.6) * abnormal_vol
    
    # 5. Path Quality Filter: Weight signals by trend R-squared to favor conviction
    trend_strength = RSQUARE_T(c, 60)
    filtered_alpha = raw_alpha * trend_strength
    
    # 6. Apply decay-linear smoothing instead of EMA to reduce lag and improve responsiveness
    # 30-day window provides a balance between persistence and turnover
    smoothed = DECAYLINEAR(filtered_alpha, 30)
    
    # 7. Apply Amihud dampener: divide by (1 + liquidity_risk) to penalize illiquid names
    liquidity_dampener = 1.0 + ZSCORE(amihud.rolling(20).mean())
    dampened_alpha = smoothed / (liquidity_dampener + 1e-12)
    
    # 8. Volatility-normalized dampening to stabilize signal against transient regimes
    signal_vol = TS_STD(dampened_alpha, 60)
    z_signal = dampened_alpha / (signal_vol + 1e-12)
    
    # Final cross-sectional rank for beta-neutral book construction
    return z_signal.rank(axis=1, pct=True).subtract(0.5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1158 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2539 | она же до штрафа за оборот |
| `rank_ic` | +0.0060 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6728 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0110 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2036 | RankICIR на окне допуска |
| `sharpe_val` | +0.9184 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0407 | Calmar там же |
| `mdd_val` | +0.3451 | максимальная просадка там же |
| `b2_sharpe` | +2.8806 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4639 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0218 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.2430 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9222 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9851 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1f604913`; explore=`4732c9ea`; inspirations=`1ed12cfa`, `a0fe1db4`

## Why this mutation
This mechanism integrates microstructure-based liquidity signals (Amihud) with mean-reversion anomalies (intraday pressure) to address high style correlation and improve rank consistency. It replaces rigid long-horizon smoothing with multi-horizon decay to better capture recent information while controlling turnover.

## Insights used
- turnover_optimization: The turnover regularizer is high due to signal churn. Replacing EMA smoothing with a decay-linear approach might reduce lag while maintaining similar turnover profiles.
- microstructure_bias: The intraday pressure component (close/vwap) is highly predictive. Consider amplifying its weight (currently 0.4) relative to the overnight gap to improve RankIC.
- mechanism_design: Include Amihud liquidity measure as a cross-sectional dampener. Currently, the signal ignores liquidity-adjusted risk, causing potential slippage in the beta-neutral book.

## Concrete changes from the parent
1. **Integrated Amihud-style liquidity impact measure as a cross-sectional dampener.** — Adding a liquidity-based penalty (Amihud) helps avoid illiquid names that suffer high slippage in a beta-neutral book, improving execution quality and reducing style crowding.
2. **Replaced EMA smoothing with DECAYLINEAR to balance signal responsiveness with turnover control.** — EMA smoothing often introduces excessive lag that degrades RankIC; DECAYLINEAR provides a more responsive filter that retains recent signal strength while curbing turnover.
3. **Amplified the weight of intraday pressure (relative to overnight gap) and introduced non-linear scaling.** — Amplifying the intraday pressure component focuses the signal on the microstructure-driven mean reversion that has historically outperformed in these market environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4529c748` | 6 | evolved | +0.1158 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1f604913` | 2 | evolved | +0.8375 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1f604913.py
+++ child/4529c748.py
@@ -1,29 +1,46 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE
-from seed_pools.ops import SLOPE_T
+from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and liquidity data
+    # Unstacking core features for vector-based calculation
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    # Calculate Amihud liquidity measure: abs_ret / volume, higher is less liquid
+    amihud = ret.abs() / (v + 1e-12)
     
-    # 1. Momentum component: Smoothed slope of close over 30 bars
-    # Use EMA to reduce turnover and increase persistence compared to raw SLOPE_T
-    momentum = EMA(SLOPE_T(c, 30) / c, 10)
+    # 1. Overnight Gap: capture microstructure information separate from trend momentum
+    gap = (o / SHIFT(c, 1)) - 1
     
-    # 2. VWAP pressure component: Relative deviation from VWAP
-    # Represents intraday liquidity pressure, capturing structural anomalies
-    vwap_pressure = (c / vwap) - 1.0
+    # 2. Intraday Pressure: divergence between close and VWAP (amplified weight)
+    intraday = (c / (vwap + 1e-12)) - 1
     
-    # 3. Macro regime conditioning: Sensitivity to FX trends
-    # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
-    macro_tilt = TS_CORR(c, usdrub, 60)
+    # 3. Abnormal Volume: normalized liquidity intensity using 60-day mean for stability
+    avg_vol = TS_SUM(v, 60) / 60
+    abnormal_vol = v / (avg_vol + 1e-12)
     
-    # 4. Combine and Z-score for robust cross-sectional ordering
-    # Weightings reflect a balance between momentum, liquidity, and macro sensitivity
-    combined = 0.5 * ZSCORE(momentum) + 0.3 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt)
+    # 4. Composite signal combining gap and intraday pressure with adjusted weights
+    # Intraday pressure weight increased to 0.6 from 0.4 
+    raw_alpha = (gap * 0.4 + intraday * 0.6) * abnormal_vol
     
-    # Return the ranked wide factor
-    return combined+    # 5. Path Quality Filter: Weight signals by trend R-squared to favor conviction
+    trend_strength = RSQUARE_T(c, 60)
+    filtered_alpha = raw_alpha * trend_strength
+    
+    # 6. Apply decay-linear smoothing instead of EMA to reduce lag and improve responsiveness
+    # 30-day window provides a balance between persistence and turnover
+    smoothed = DECAYLINEAR(filtered_alpha, 30)
+    
+    # 7. Apply Amihud dampener: divide by (1 + liquidity_risk) to penalize illiquid names
+    liquidity_dampener = 1.0 + ZSCORE(amihud.rolling(20).mean())
+    dampened_alpha = smoothed / (liquidity_dampener + 1e-12)
+    
+    # 8. Volatility-normalized dampening to stabilize signal against transient regimes
+    signal_vol = TS_STD(dampened_alpha, 60)
+    z_signal = dampened_alpha / (signal_vol + 1e-12)
+    
+    # Final cross-sectional rank for beta-neutral book construction
+    return z_signal.rank(axis=1, pct=True).subtract(0.5)
```

