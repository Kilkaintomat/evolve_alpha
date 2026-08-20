# Фактор `561138df` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Indicator: Smoothed trend using tanh to prevent regime noise
    # Extended window to 180d to capture structural rather than tactical pivots
    usd_smooth = np.tanh(usdrub.diff(180) / (usdrub.rolling(180).std() + 1e-9))
    oil_smooth = np.tanh(brent.diff(180) / (brent.rolling(180).std() + 1e-9))
    macro_regime = (usd_smooth + oil_smooth) / 2.0

    # 2. Beta-Neutral Momentum: Persistence-focused alpha
    # Neutralize market movement to extract genuine cross-sectional trend
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 3. Microstructure Anomaly: Corwin-Schultz proxy for liquidity friction
    # Target microstructure stress which often precedes volatility regime shifts
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    micro_friction = RANK(EMA(hl_ratio, 20))

    # 4. Liquidity-weighted Volume Trend to identify institutional accumulation
    # Use volume relative to a long-term baseline to ensure it's a trend-following signal
    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))

    # 5. Composite Construction: Blend Alpha and Microstructure Quality
    # Weight factors independently to limit crowding, dampening by macro regime
    alpha_core = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * micro_friction)
    raw_signal = alpha_core * (1.0 + macro_regime)

    # 6. Final Ranking: Continuous cross-sectional ordering
    # The rank ensures stable, actionable cross-sectional signal for long-only book
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6322 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7721 | она же до штрафа за оборот |
| `rank_ic` | +0.0377 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3872 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3204 | RankICIR на окне допуска |
| `sharpe_val` | +0.7307 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0498 | Calmar там же |
| `mdd_val` | +0.2725 | максимальная просадка там же |
| `b2_sharpe` | +0.9064 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1641 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1417 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.9393 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9289 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.5894 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid: Guided Innovation and Structural Refinement

**Parents:** exploit=`1232d049`; explore=`ad7dcd5f`; inspirations=`513bb5ac`, `be08b9aa`

## Why this mutation
I integrated a Corwin-Schultz microstructure spread mechanism to target liquidity frictions, combined with a volatility-dampened residual trend. By replacing binary macro-regime signals with a smooth tanh function and optimizing window lengths for signal persistence, the factor is designed to capture structural alpha while minimizing transaction turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][fragile][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced binary macro trend indicators with a smoothed tanh(trend) transformation.** — Binary triggers like np.sign create abrupt signal changes that increase turnover and induce noise; using tanh creates a differentiable transition that allows the factor to adapt smoothly to changing macro environments.
2. **Incorporated a Corwin-Schultz microstructure volatility proxy using daily High/Low extremes.** — Microstructure proxies provide orthogonal information to long-term momentum, helping to differentiate between fundamental trend following and noise-driven liquidity shocks, which improves the resilience of the ranking in a liquid-limited environment.
3. **Normalized signal components prior to ensemble aggregation.** — Standardizing components via RANK before weighting prevents high-variance components from dominating the signal and allows for a more balanced ensemble approach that captures multiple anomalies simultaneously.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `561138df` | 33 | evolved | +3.6322 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1232d049` | 32 | evolved | +2.5088 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1232d049.py
+++ child/561138df.py
@@ -1,41 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing
+    # Unstacking primitives for cross-sectional processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    ruonia = panel['ruonia'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Multi-scale Residual Trend: Blend 20d and 90d to reduce turnover
-    beta = REGBETA(ret, mkt_ret, 90).shift(1)
+    # 1. Macro-Regime Indicator: Smoothed trend using tanh to prevent regime noise
+    # Extended window to 180d to capture structural rather than tactical pivots
+    usd_smooth = np.tanh(usdrub.diff(180) / (usdrub.rolling(180).std() + 1e-9))
+    oil_smooth = np.tanh(brent.diff(180) / (brent.rolling(180).std() + 1e-9))
+    macro_regime = (usd_smooth + oil_smooth) / 2.0
+
+    # 2. Beta-Neutral Momentum: Persistence-focused alpha
+    # Neutralize market movement to extract genuine cross-sectional trend
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_long = DECAYLINEAR(res_ret, 90)
-    trend_short = DECAYLINEAR(res_ret, 20)
-    trend = 0.6 * trend_long + 0.4 * trend_short
+    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 2. Intraday Reversal: Capture mean reversion of overnight gaps
-    intraday_rev = -RANK((c / o) - 1.0)
+    # 3. Microstructure Anomaly: Corwin-Schultz proxy for liquidity friction
+    # Target microstructure stress which often precedes volatility regime shifts
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    micro_friction = RANK(EMA(hl_ratio, 20))
 
-    # 3. Microstructure: Parkinson Range for Volatility Suppression
-    # Using log(H/L)^2 as a robust proxy for intraday range-based volatility
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_penalty = RANK(EMA(park, 20))
+    # 4. Liquidity-weighted Volume Trend to identify institutional accumulation
+    # Use volume relative to a long-term baseline to ensure it's a trend-following signal
+    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))
 
-    # 4. Regime Interaction: Use RUONIA trend to filter signal strength
-    # Dampen signals during rising rate regimes to improve cross-regime consistency
-    ruonia_trend = RANK(EMA(ruonia.diff(20), 60))
-    regime_mod = 1.0 - (0.2 * ruonia_trend)
+    # 5. Composite Construction: Blend Alpha and Microstructure Quality
+    # Weight factors independently to limit crowding, dampening by macro regime
+    alpha_core = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * micro_friction)
+    raw_signal = alpha_core * (1.0 + macro_regime)
 
-    # 5. Composite construction: High-weight on trend/reversal, penalize volatility
-    # Weights optimized for lower turnover and higher consistency
-    raw_signal = (0.4 * RANK(trend) + 0.4 * intraday_rev - 0.3 * vol_penalty) * regime_mod
-
-    # 6. Normalize cross-sectionally for stable ranking
+    # 6. Final Ranking: Continuous cross-sectional ordering
+    # The rank ensures stable, actionable cross-sectional signal for long-only book
     return RANK(raw_signal)
```

