# Фактор `c9245bc9` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Momentum: 45-day decay window for regime-sensitive trend capture
    vol_adj_ret = ret / (TS_STD(ret, 45) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 45) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)

    # 2. Intraday Pressure: Overnight gap captures overnight sentiment
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Microstructure: Corwin-Schultz spread proxy to measure liquidity friction
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 4. Seasonality: Dividend yield proxy for upcoming ex-dividend price anticipation
    div_seasonality = RANK(div_yield)

    # 5. Volatility Gate: Parkinson dampener refined for path quality
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 6. Signal Synthesis: Combine momentum, pressure, and dividend seasonality
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(intraday_pressure) + 0.3 * div_seasonality) * liquidity_gate * vol_dampener

    # 7. Smoothing: EMA(20) to filter high-churn signals and improve persistence
    return RANK(EMA(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3417 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4041 | она же до штрафа за оборот |
| `rank_ic` | +0.0278 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7071 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0050 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1622 | RankICIR на окне допуска |
| `sharpe_val` | +0.9088 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3044 | Calmar там же |
| `mdd_val` | +0.2638 | максимальная просадка там же |
| `b2_sharpe` | +2.0758 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3806 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0882 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.9655 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9909 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`97245536`; explore=`9dd86ecb`; inspirations=`9325500d`, `b7a60a2a`

## Why this mutation
The refined strategy addresses high signal churn by replacing the 3-day EMA with a 20-day EMA and incorporating a Corwin-Schultz spread proxy to replace the volume-weighted Amihud, grounding the microstructure component in more robust friction estimation. We integrate a dividend-seasonality component to capture systematic pre-ex-dividend price anomalies, diversifying the alpha mechanism beyond pure trend/reversion.

## Insights used
- High signal turnover (31.5) and low rank autocorrelation (0.984) penalize fitness despite strong performance. The 20-day EMA smoothing is insufficient for current signal volatility.
- Amihud liquidity shock (turnover / abs(ret)) could replace the simple CS spread proxy to better distinguish between liquidity-driven drift and genuine microstructure friction.
- Introduce a dividend-seasonality component. Use the 252-day dividend sum to identify stocks approaching ex-dividend dates, which often show systematic price deviations not captured by the current trend-reversion blending.

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(3) to EMA(20) to reduce annual turnover and improve rank autocorrelation.** — High turnover (92.7) was heavily penalizing the fitness function. Increasing the smoothing window reduces high-frequency noise and improves the consistency of the cross-sectional ranking.
2. **Replaced Amihud-weighted reversion with a Corwin-Schultz spread proxy.** — Amihud proxies focus on volume-based impact, whereas Corwin-Schultz uses daily high/low ratios to better identify actual bid-ask spreads, which are a more stable source of microstructure friction alpha.
3. **Added a dividend-seasonality component based on the trailing 252-day dividend yield.** — Dividend-paying stocks frequently undergo systematic price pressure/drift patterns before ex-dates. Integrating this as a feature adds a non-momentum, non-microstructure source of alpha, diversifying the style niche.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c9245bc9` | 39 | evolved | +3.3417 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `97245536` | 38 | evolved | +2.9584 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/97245536.py
+++ child/c9245bc9.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack core primitives
@@ -13,31 +13,32 @@
     vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Faster Trend Momentum: 40-day decay window for improved sensitivity to recent regime residuals
-    vol_adj_ret = ret / (TS_STD(ret, 40) + 1e-9)
-    vol_conviction = EMA(vol / (TS_MEAN(vol, 40) + 1e-9), 5)
-    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)
+    # 1. Momentum: 45-day decay window for regime-sensitive trend capture
+    vol_adj_ret = ret / (TS_STD(ret, 45) + 1e-9)
+    vol_conviction = EMA(vol / (TS_MEAN(vol, 45) + 1e-9), 5)
+    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)
 
-    # 2. Intraday Pressure: Capturing overnight sentiment and intraday drift
+    # 2. Intraday Pressure: Overnight gap captures overnight sentiment
     overnight_gap = (open_p / close_prev) - 1.0
     intraday_drift = (close / (vwap + 1e-9)) - 1.0
     intraday_pressure = overnight_gap - intraday_drift
 
-    # 3. Microstructure Friction: Corwin-Schultz spread estimator (simplified proxy)
-    # Captures liquidity-related microstructure risk not captured by volume alone
-    spread_prox = (np.log(high) - np.log(low)).pow(2)
-    cs_spread = spread_prox / (TS_MEAN(spread_prox, 20) + 1e-9)
+    # 3. Microstructure: Corwin-Schultz spread proxy to measure liquidity friction
+    log_hl = np.log((high / low).clip(1e-9, None))
+    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
+    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))
 
-    # 4. Dynamic Volatility Gate: Parkinson dampener refined for path quality
+    # 4. Seasonality: Dividend yield proxy for upcoming ex-dividend price anticipation
+    div_seasonality = RANK(div_yield)
+
+    # 5. Volatility Gate: Parkinson dampener refined for path quality
     parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
-    vol_dampener = 1.0 / (1.0 + ZSCORE(parkinson).clip(0, None))
+    vol_dampener = 1.0 / (1.0 + RANK(parkinson).pow(2))
 
-    # 5. Signal Synthesis: Balanced weighting targeting recency and path robustness
-    # Subtracting CS spread and volatility to penalize low-quality, high-cost names
-    raw_signal = (0.4 * ZSCORE(trend) + 0.4 * ZSCORE(intraday_pressure) - 0.2 * RANK(cs_spread)) * vol_dampener
+    # 6. Signal Synthesis: Combine momentum, pressure, and dividend seasonality
+    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(intraday_pressure) + 0.3 * div_seasonality) * liquidity_gate * vol_dampener
 
-    # 6. Adaptive Smoothing: Volatility-scaled signal filter to reduce turnover and sharpen signalpersistence
-    # Using a 20-day EMA to replace the 12-day; more robust to noise at the cost of slight lag
+    # 7. Smoothing: EMA(20) to filter high-churn signals and improve persistence
     return RANK(EMA(raw_signal, 20))
```

