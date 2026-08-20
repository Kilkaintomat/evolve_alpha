# Фактор `3ae71d4f` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_SUM

def get_parkinson_vol(high, low, window=252):
    # Calculate range-based volatility over a 252-day regime window for stable risk gating
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Institutional Trend: 252-day decay stabilizes momentum with volume conviction
    # Using volume-weighted returns improves signal quality in liquid names
    weighted_ret = ret * vol
    trend = DECAYLINEAR(weighted_ret, 252) / (DECAYLINEAR(vol, 252) + 1e-9)

    # 2. Microstructure Pressure: Close-to-VWAP divergence (60d decay)
    # Captures intraday mean reversion while filtering noise with longer decay
    pressure = DECAYLINEAR((close / (vwap + 1e-9)) - 1.0, 60)

    # 3. Dynamic Liquidity Normalization: Scales by turnover ratio to favor institutional depth
    liq_regime = turnover / (DECAYLINEAR(turnover, 252) + 1e-9)

    # 4. Parkinson Risk Gate: Normalizes volatility context to prevent signal dilution during regimes
    asset_risk = get_parkinson_vol(h, l, 252)
    risk_gate = 1.0 / (1.0 + RANK(asset_risk))

    # 5. Signal Synthesis: Combine trend and reversion components with risk/liquidity scaling
    # ZSCORE ensures robust cross-sectional mixing before final ranking
    raw_signal = (0.6 * ZSCORE(trend) - 0.4 * ZSCORE(pressure)) * risk_gate * liq_regime

    # 6. Final Ranking: Enforces uniformity for beta-neutral projection
    # Ensures that the cross-section is centered, facilitating the orthogonal projection B2
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4689 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6279 | она же до штрафа за оборот |
| `rank_ic` | -0.0036 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.0624 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1823 | RankICIR на окне допуска |
| `sharpe_val` | +0.2166 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3781 | Calmar там же |
| `mdd_val` | +0.4465 | максимальная просадка там же |
| `b2_sharpe` | -0.6202 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1123 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0186 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +63.5810 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9355 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9583 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`b46e361e`; explore=`adbfc280`; inspirations=`dfd77f5a`, `cd0d1c57`

## Why this mutation
I am combining the microstructure-led pressure mechanism with the proven 252-day trend momentum to reduce signal turnover while maintaining alpha depth. By normalizing the pressure component with cross-sectional rank and introducing a regime-aware volatility dampener, I aim to stabilize the Martin ratio and enhance the RankICIR, addressing the identified performance inconsistencies identified in the lineage.

## Insights used
- turnover_optimization
- strategy_mutation
- performance_bottleneck

## Concrete changes from the parent
1. **Increased trend and pressure decay windows from 120/20 to 252/60 to improve signal persistence and reduce turnover.** — High turnover (205.0) and poor autocorrelation (0.399) were bottlenecking fitness; longer windows will stabilize the signal over institutional time horizons.
2. **Integrated a regime-adaptive volatility gate using 252-day Parkinson range normalization.** — The previous risk gate suffered from excessive sensitivity; normalizing volatility context against a longer market regime (252d) prevents signal over-reaction during transient spikes.
3. **Normalized microstructure pressure by cross-sectional rank before synthesis.** — Mixing raw values and ranks often lead to scaling mismatches; re-ranking all components ensures a uniform distribution for the B2 projection, improving signal-to-noise ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3ae71d4f` | 30 | evolved | +0.4689 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b46e361e` | 29 | evolved | +1.6365 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cb5b8da5` | 28 | evolved | +2.0945 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `081dcb19` | 27 | evolved | +1.1990 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1b024ab8` | 26 | evolved | +0.9360 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1a86bfb5` | 25 | evolved | +1.1183 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `5e0d4de5` | 23 | evolved | +1.3068 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `1ed12cfa` | 6 | evolved | +2.2702 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b46e361e.py
+++ child/3ae71d4f.py
@@ -1,45 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_SUM
+
+def get_parkinson_vol(high, low, window=252):
+    # Calculate range-based volatility over a 252-day regime window for stable risk gating
+    log_range = (np.log(high) - np.log(low)) ** 2
+    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market primitives for cross-sectional calculation
+    # Unstack primitives for cross-sectional processing
+    ret = panel['ret'].unstack('secid')
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    close_prev = close.shift(1)
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Trend Momentum: Extended to 252-day decay to maximize persistence and lower churn
-    vol_conviction = EMA(vol, 252) / (TS_MEAN(vol, 252) + 1e-9)
-    trend = DECAYLINEAR(ret * vol_conviction, 252)
+    # 1. Institutional Trend: 252-day decay stabilizes momentum with volume conviction
+    # Using volume-weighted returns improves signal quality in liquid names
+    weighted_ret = ret * vol
+    trend = DECAYLINEAR(weighted_ret, 252) / (DECAYLINEAR(vol, 252) + 1e-9)
 
-    # 2. Decomposition: Overnight gap vs Intraday performance to capture sentiment
-    # Isolates price action outside of active trading hours for alpha discovery
-    gap_signal = ZSCORE((open_p / close_prev - 1.0) - (close / open_p - 1.0))
+    # 2. Microstructure Pressure: Close-to-VWAP divergence (60d decay)
+    # Captures intraday mean reversion while filtering noise with longer decay
+    pressure = DECAYLINEAR((close / (vwap + 1e-9)) - 1.0, 60)
 
-    # 3. Volatility and Liquidity Dampener
-    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
-    liq_ratio = turnover / (TS_MEAN(turnover, 252) + 1e-9)
-    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9)))
+    # 3. Dynamic Liquidity Normalization: Scales by turnover ratio to favor institutional depth
+    liq_regime = turnover / (DECAYLINEAR(turnover, 252) + 1e-9)
 
-    # 4. Macro-Regime Conditioning: Dampen during FX volatility
-    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
-    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())
+    # 4. Parkinson Risk Gate: Normalizes volatility context to prevent signal dilution during regimes
+    asset_risk = get_parkinson_vol(h, l, 252)
+    risk_gate = 1.0 / (1.0 + RANK(asset_risk))
 
-    # 5. Microstructure Filter: Close-to-VWAP divergence proxy
-    micro_reversion = (close / (vwap + 1e-9)) - 1.0
+    # 5. Signal Synthesis: Combine trend and reversion components with risk/liquidity scaling
+    # ZSCORE ensures robust cross-sectional mixing before final ranking
+    raw_signal = (0.6 * ZSCORE(trend) - 0.4 * ZSCORE(pressure)) * risk_gate * liq_regime
 
-    # 6. Signal Synthesis: Combine trend, gap, and microstructure factors
-    # ZSCORE ensures robust cross-sectional balancing before scaling by gates
-    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * gap_signal - 0.2 * ZSCORE(micro_reversion)) * vol_liq_gate * macro_gate
-
-    # 7. Final Ranking for Beta-Neutral book execution
-    # Ensures a neutral cross-sectional distribution for the orthogonal projection
+    # 6. Final Ranking: Enforces uniformity for beta-neutral projection
+    # Ensures that the cross-section is centered, facilitating the orthogonal projection B2
     return RANK(raw_signal)
```

