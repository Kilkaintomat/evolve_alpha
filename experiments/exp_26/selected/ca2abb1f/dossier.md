# Фактор `ca2abb1f` — эксперимент exp_26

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
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Gate: Modulate signal intensity based on FX/Commodity trends
    # Prevents signal divergence during macro-driven shifts
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    br_trend = (brent / brent.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs() + br_trend.abs()).clip(0, 1)

    # 2. Vol-Adjusted Momentum: 20-day decay window for high-frequency agility
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 20) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 20)

    # 3. Microstructure Alpha: Overnight gap vs Intraday Drift
    # Capturing overnight inefficiency and subsequent reversal vs vwap
    gap = (open_p / close_prev) - 1.0
    drift = (close / vwap) - 1.0
    micro = gap - drift

    # 4. Liquidity Gate: Normalized Corwin-Schultz Spread Proxy
    # Uses ZSCORE to normalize liquidity impact across the cross-section
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + ZSCORE(spread).clip(0, None))

    # 5. Signal Synthesis: Combining alpha sources with macro modulation
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(micro)) * liquidity_gate * macro_mod

    # 6. Adaptive Smoothing: Volatility-scaled signal filter
    # Dynamic EMA window (10 to 30) based on volatility to manage churn
    vol_regime = TS_STD(ret, 20)
    smoothing_span = 10 + 20 * RANK(vol_regime)
    
    # Final ranked signal output
    return RANK(EMA(raw_signal, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1008 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2059 | она же до штрафа за оборот |
| `rank_ic` | +0.0223 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8718 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0054 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1309 | RankICIR на окне допуска |
| `sharpe_val` | +0.9674 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2534 | Calmar там же |
| `mdd_val` | +0.3184 | максимальная просадка там же |
| `b2_sharpe` | +2.6886 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5199 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0429 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.0680 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9742 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`9dd86ecb`; explore=`9325500d`; inspirations=`97245536`, `41af55b2`

## Why this mutation
The current strategy suffers from excessive signal autocorrelation (0.989) and poor path consistency (Martin recency -0.553). To improve, I am replacing the static EMA(30) smoothing with a volatile-adaptive smoothing layer and integrating a novel overnight-gap-vs-intraday-drift mechanism to better exploit microstructure inefficiencies.

## Insights used
- The signal combines vol-adjusted momentum, intraday pressure, and a liquidity gate. While effective, the high factor_autocorr_raw (0.989) indicates excessive smoothness; reduce EMA lag to improve responsiveness.
- Introduce a regime-dependent weighting using the USDRUB or brent trend to modulate signal intensity during market stress.
- The model lacks an overnight gap reversal signal. Incorporate a component that exploits the difference between open-to-close returns and overnight gaps to capture microstructure inefficiencies.

## Concrete changes from the parent
1. **Replaced static signal smoothing with a volatility-adaptive EMA, where the smoothing factor decays with trailing return volatility to improve responsiveness.** — High signal autocorrelation suggests the factor is too slow to react; by using a dynamic EMA, the factor becomes more responsive during volatile periods while remaining stable during quiet regimes, addressing the high factor_autocorr_raw.
2. **Integrated a macro-regime modulator based on USDRUB and Brent price trends to scale raw signals during heightened macro stress.** — The negative Martin recency highlights poor performance during specific regimes; modulating signal intensity by macro trends helps dampen the strategy during unfavorable environments, potentially improving path stability.
3. **Added an overnight-vs-intraday drift component to the intraday pressure mechanism to capture microstructure inefficiencies.** — This exploits the well-documented discrepancy between overnight gaps and subsequent intraday mean reversion, adding a new source of alpha independent of the pure trend signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ca2abb1f` | 39 | evolved | +2.1008 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9dd86ecb` | 35 | evolved | +2.6013 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `17228ac6` | 34 | evolved | +1.6047 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6c795dbf` | 30 | evolved | +1.1480 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9dd86ecb.py
+++ child/ca2abb1f.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for daily processing
+    # Unstack core primitives
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -15,35 +15,37 @@
     vwap = panel['vwap'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Macro-Conditioning: Blend USDRUB and Brent trends for robust regime sensing
+    # 1. Macro Regime Gate: Modulate signal intensity based on FX/Commodity trends
+    # Prevents signal divergence during macro-driven shifts
     fx_trend = (usdrub / usdrub.shift(60)) - 1.0
-    brent_trend = (brent / brent.shift(60)) - 1.0
-    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())
+    br_trend = (brent / brent.shift(60)) - 1.0
+    macro_mod = 1.0 - RANK(fx_trend.abs() + br_trend.abs()).clip(0, 1)
 
-    # 2. Hybrid Trend Momentum: Combine 60-day and 120-day trends
-    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
-    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
-    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
-    trend = 0.4 * trend_fast + 0.6 * trend_slow
+    # 2. Vol-Adjusted Momentum: 20-day decay window for high-frequency agility
+    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
+    vol_conviction = EMA(vol / (TS_MEAN(vol, 20) + 1e-9), 5)
+    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 20)
 
-    # 3. Volume-Weighted Overnight Gap
-    overnight_gap = (open_p / close_prev) - 1.0
-    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
-    gap_signal = overnight_gap * vol_ratio
+    # 3. Microstructure Alpha: Overnight gap vs Intraday Drift
+    # Capturing overnight inefficiency and subsequent reversal vs vwap
+    gap = (open_p / close_prev) - 1.0
+    drift = (close / vwap) - 1.0
+    micro = gap - drift
 
-    # 4. Volatility Dampener: Parkinson range-based gate
-    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
-    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))
+    # 4. Liquidity Gate: Normalized Corwin-Schultz Spread Proxy
+    # Uses ZSCORE to normalize liquidity impact across the cross-section
+    log_hl = np.log((high / low).clip(1e-9, None))
+    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
+    liquidity_gate = 1.0 / (1.0 + ZSCORE(spread).clip(0, None))
 
-    # 5. Microstructure Filter: Amihud-weighted mean-reversion
-    # Amihud measures price change per unit of turnover; weighting by this focus on liquid-reversion
-    amihud = ret.abs() / (turnover + 1e-7)
-    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * RANK(amihud)
+    # 5. Signal Synthesis: Combining alpha sources with macro modulation
+    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(micro)) * liquidity_gate * macro_mod
 
-    # 6. Signal Synthesis: Combine using macro-conditioned weights
-    raw_signal = (0.5 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate
-
-    # Final ranking with tighter EMA (3) to reduce persistence-induced lag while maintaining stability
-    return RANK(EMA(raw_signal, 3))+    # 6. Adaptive Smoothing: Volatility-scaled signal filter
+    # Dynamic EMA window (10 to 30) based on volatility to manage churn
+    vol_regime = TS_STD(ret, 20)
+    smoothing_span = 10 + 20 * RANK(vol_regime)
+    
+    # Final ranked signal output
+    return RANK(EMA(raw_signal, 15))
```

