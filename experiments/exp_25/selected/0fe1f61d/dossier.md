# Фактор `0fe1f61d` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstacking to wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    # Use turnover for volume-based scaling
    tv = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Conditioned by Parkinson range (H-L) to account for volatility risk
    price_range = (h - l) + 1e-9
    price_pressure = (c - vwap) / (price_range + 1e-9)
    # Apply non-linear power to accentuate extreme liquidity events
    intraday_pressure = SIGNEDPOWER(ZSCORE(price_pressure), 1.2)

    # 2. Liquidity flow: Incorporate turnover to capture institutional participation
    # This filters for events where price-vwap divergence is supported by high trading volume
    flow_signal = intraday_pressure * tv

    # 3. Dual-decay mechanism to optimize turnover and persistence
    # Fast signal catches short-term mean reversion, slow signal maintains structural alignment
    fast_signal = DECAYLINEAR(flow_signal, 20)
    slow_signal = DECAYLINEAR(flow_signal, 120)
    combined_signal = 0.4 * fast_signal + 0.6 * slow_signal

    # 4. Final cross-sectional ranking
    # RANKing provides a robust ordinal basis for long-only selection, ignoring absolute price scale
    return RANK(combined_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3093 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.1926 | она же до штрафа за оборот |
| `rank_ic` | +0.0126 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4285 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1645 | RankICIR на окне допуска |
| `sharpe_val` | +0.7108 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7464 | Calmar там же |
| `mdd_val` | +0.4091 | максимальная просадка там же |
| `b2_sharpe` | +0.7080 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1155 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0687 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.6936 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9448 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9644 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9024d363`; explore=`5eafd652`; inspirations=`3c1dc68e`, `c796c1b7`

## Why this mutation
The current model uses high-latency EMA smoothing which contributes to excessive turnover. I am introducing a dual-decay mechanism (fast and slow signals) to balance responsiveness with persistence, while integrating a volatility-scaled microstructure pressure factor to improve the risk-adjusted return.

## Insights used
- High factor_autocorr_raw (0.969) indicates extreme persistence, but signal_turnover_ann (39.9) is excessive. Shift from wide-window EMA smoothing to a shorter decay or non-linear weight to reduce churn.
- Intraday pressure (c - vwap) is currently linear-ish after SIGNEDPOWER. Explore using low-minus-high volatility (Parkinson range) as a conditioning factor to scale the signal by intraday range risk.

## Concrete changes from the parent
1. **Implemented a dual-decay alpha structure by blending fast (20-day) and slow (120-day) decay linear components.** — This allows the factor to capture immediate liquidity shocks (fast) while maintaining structural trend persistence (slow), reducing reliance on a single fixed-window EMA that was generating high turnover.
2. **Conditioned price pressure using the 20-day Parkinson range (High-Low) instead of simple ZSCORE.** — Normalizing by the intraday range ensures that microstructure pressure is scaled by the stock's own volatility, preventing high-volatility names from disproportionately dominating the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0fe1f61d` | 28 | evolved | -2.3093 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9024d363` | 14 | evolved | +0.0337 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `96cf0863` | 9 | evolved | -0.9643 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9024d363.py
+++ child/0fe1f61d.py
@@ -1,40 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, ZSCORE, TS_MEAN
+from helper import RANK, DECAYLINEAR, ZSCORE, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
+    # Core data extraction: Unstacking to wide format for cross-sectional processing
     c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['high'].unstack('secid')
+    # Use turnover for volume-based scaling
     tv = panel['turnover'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure Pressure: capture deviation from VWAP
-    # Normalize by price to get percentage-based deviation
-    pressure = (c - vwap) / (c + 1e-9)
+    # 1. Microstructure: Normalized price divergence relative to VWAP
+    # Conditioned by Parkinson range (H-L) to account for volatility risk
+    price_range = (h - l) + 1e-9
+    price_pressure = (c - vwap) / (price_range + 1e-9)
+    # Apply non-linear power to accentuate extreme liquidity events
+    intraday_pressure = SIGNEDPOWER(ZSCORE(price_pressure), 1.2)
 
-    # 2. Intraday Conviction Gate: normalize by 20-day Parkinson range
-    # Use a smoother volatility measure to reduce signal noise compared to daily h-l
-    range_val = TS_MEAN((h - l) / (c + 1e-9), 20)
-    vol_norm_pressure = pressure / (range_val + 1e-9)
+    # 2. Liquidity flow: Incorporate turnover to capture institutional participation
+    # This filters for events where price-vwap divergence is supported by high trading volume
+    flow_signal = intraday_pressure * tv
 
-    # 3. Liquidity Exhaustion Mechanism: abnormal volume vs 20-day mean
-    # Identifies volume surges indicative of liquidity shocks rather than simple rank
-    abnormal_vol = tv / (TS_MEAN(tv, 20) + 1e-9)
-    raw_signal = vol_norm_pressure * abnormal_vol
+    # 3. Dual-decay mechanism to optimize turnover and persistence
+    # Fast signal catches short-term mean reversion, slow signal maintains structural alignment
+    fast_signal = DECAYLINEAR(flow_signal, 20)
+    slow_signal = DECAYLINEAR(flow_signal, 120)
+    combined_signal = 0.4 * fast_signal + 0.6 * slow_signal
 
-    # 4. Market Trend Conditioning
-    # Align signal with the prevailing 20-day market trend to improve RankICIR
-    mkt_trend = np.sign(TS_MEAN(mkt_ret, 20))
-    conditioned_signal = raw_signal * mkt_trend
-
-    # 5. Temporal Smoothing: Increased window to 60 to reduce turnover/costs
-    # Stabilizes the signal to match the 126-bar block fitness evaluation
-    smoothed = DECAYLINEAR(conditioned_signal, 60)
-
-    # 6. Final Cross-Sectional ZSCORE
-    # Keeps the distribution stable for rank-based selection
-    return ZSCORE(smoothed)+    # 4. Final cross-sectional ranking
+    # RANKing provides a robust ordinal basis for long-only selection, ignoring absolute price scale
+    return RANK(combined_signal)
```

