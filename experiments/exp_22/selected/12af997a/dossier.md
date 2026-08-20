# Фактор `12af997a` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series: price and volume data
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure signal: Corwin-Schultz spread proxy
    # Captured via log range squared; a proxy for daily liquidity friction.
    # Using 2-day smoothing for better responsiveness vs noise
    range_sq = (np.log(h / lo))**2
    h_lo_2 = (np.log(h.shift(1) / lo.shift(1)))**2
    spread = EMA(range_sq, 2) + EMA(h_lo_2, 2)
    
    # 2. VWAP-Relative Pressure: Close vs VWAP
    # Identifies intraday exhaustion/pressure; a standard alpha component.
    vwap_pressure = c / vwap - 1.0
    
    # 3. Combine microstructure and relative price pressure
    # Using rank to ensure cross-sectional robustness and limit outlier effects.
    # Inverse spread rank (higher spread = lower liquidity = lower quality anomaly).
    signal = RANK(vwap_pressure) * (1.0 - RANK(spread))
    
    # 4. Volatility Scaling
    # Normalize by 60-day return volatility to ensure signal stability in high-vol regimes.
    vol = TS_STD(c.pct_change(fill_method=None), 60)
    scaled_signal = signal / (vol + 1e-9)
    
    # 5. Decay and final ranking
    # Apply 40-bar linear decay to smooth turnover and align with information decay horizon.
    return DECAYLINEAR(scaled_signal, 40)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3713 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3920 | она же до штрафа за оборот |
| `rank_ic` | +0.0239 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2895 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2778 | RankICIR на окне допуска |
| `sharpe_val` | +0.8230 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1432 | Calmar там же |
| `mdd_val` | +0.2612 | максимальная просадка там же |
| `b2_sharpe` | +0.1704 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0239 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0924 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.2815 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9990 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9891 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d943fb69`; explore=`f2e7b58b`; inspirations=`b835550b`, `90e9050d`

## Why this mutation
I am synthesizing the high-alpha potential of microstructure signals (Corwin-Schultz spread, VWAP deviation) with a more robust, low-turnover decay framework. By replacing high-frequency price gap noise with volume-weighted microstructure features and applying a 40-bar decay, I aim to stabilize the signal and improve the RankIC decay horizon, moving away from high-turnover patterns that plagued Parent 2.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced high-turnover gap-based signals with a microstructure-weighted combination of Corwin-Schultz spread and VWAP-price ratio.** — High turnover is a direct fitness killer; microstructure signals like Corwin-Schultz (high-low spread) and VWAP pressure offer more stable, intraday-informed pricing signals that are less susceptible to daily open-close noise.
2. **Introduced volatility normalization and a 40-bar DECAYLINEAR to smooth the cross-sectional ranking.** — Volatility-normalizing the signal prevents high-vol stocks from dominating the ranking, and the 40-bar decay directly addresses the need for lower signal churn, improving the RankIC decay horizon compared to the previous high-turnover parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `12af997a` | 4 | evolved | +2.3713 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d943fb69` | 3 | evolved | +1.5422 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d943fb69.py
+++ child/12af997a.py
@@ -1,34 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, RSQUARE_T
+import numpy as np
+from helper import RANK, TS_STD, DECAYLINEAR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data
+    # Extract panel series: price and volume data
     c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     
-    # 1. Macro-condition: USDRUB volatility as a regime proxy
-    # We use this to scale the whole signal, dampening activity during FX-driven shocks
-    fx_vol = usdrub.pct_change().rolling(20).std()
-    regime_filter = 1.0 / (fx_vol + 1e-6)
+    # 1. Microstructure signal: Corwin-Schultz spread proxy
+    # Captured via log range squared; a proxy for daily liquidity friction.
+    # Using 2-day smoothing for better responsiveness vs noise
+    range_sq = (np.log(h / lo))**2
+    h_lo_2 = (np.log(h.shift(1) / lo.shift(1)))**2
+    spread = EMA(range_sq, 2) + EMA(h_lo_2, 2)
     
-    # 2. Trend Quality: R-squared of price over 60 days
-    # High R-squared indicates persistent trends, less noisy than simple returns
-    trend_q = RSQUARE_T(c, 60)
+    # 2. VWAP-Relative Pressure: Close vs VWAP
+    # Identifies intraday exhaustion/pressure; a standard alpha component.
+    vwap_pressure = c / vwap - 1.0
     
-    # 3. Structural Momentum: 60-day returns, trend-weighted
-    # Using 60-day window to reduce turnover and focus on slow-diffusion alpha
-    mom = (c / c.shift(60) - 1.0) * trend_q
+    # 3. Combine microstructure and relative price pressure
+    # Using rank to ensure cross-sectional robustness and limit outlier effects.
+    # Inverse spread rank (higher spread = lower liquidity = lower quality anomaly).
+    signal = RANK(vwap_pressure) * (1.0 - RANK(spread))
     
-    # 4. Liquidity weighting to ensure we only trade deep names
-    # Use 60-day average ruble volume
-    liq = TS_MEAN(v, 60)
+    # 4. Volatility Scaling
+    # Normalize by 60-day return volatility to ensure signal stability in high-vol regimes.
+    vol = TS_STD(c.pct_change(fill_method=None), 60)
+    scaled_signal = signal / (vol + 1e-9)
     
-    # 5. Combined Signal
-    # Normalize components cross-sectionally to ensure equal contribution
-    signal = RANK(mom) * RANK(liq) * regime_filter
-    
-    # 6. Final smoothing to reduce transaction costs
-    # Horizon is set to 60 days to match the momentum window and reduce turnover
-    return DECAYLINEAR(signal, 60)+    # 5. Decay and final ranking
+    # Apply 40-bar linear decay to smooth turnover and align with information decay horizon.
+    return DECAYLINEAR(scaled_signal, 40)
```

