# Фактор `4d17db06` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend Quality: Reduced lookback to 21 days (from 126) for faster regime capture
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Sentiment: Split into overnight gap and intraday reversal to capture microstructure friction
    # Overnight: (Open/PrevClose) - 1. Intraday: (Close/Open) - 1. Negatively rank intraday for reversal.
    gap = RANK((o / prev_c) - 1.0)
    intraday_rev = -RANK((c / o) - 1.0)

    # 3. Liquidity/Volume conviction:
    # Using EMA volatility of log-volume to dampen signal churn.
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 4. Composite Signal:
    # Combination of trend, sentiment components, and volume conviction.
    # Using RANK ensures bounded distribution for additive interaction.
    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)

    # 5. Final smoothing: Reduced window from 20 to 8 to improve responsiveness
    # DECAYLINEAR enforces signal persistence while minimizing churn.
    return RANK(DECAYLINEAR(raw_signal, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6756 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8652 | она же до штрафа за оборот |
| `rank_ic` | +0.0287 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7802 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2189 | RankICIR на окне допуска |
| `sharpe_val` | +0.5611 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8586 | Calmar там же |
| `mdd_val` | +0.2893 | максимальная просадка там же |
| `b2_sharpe` | +0.8258 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1207 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0858 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.8447 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9330 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9975 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7925c5fd`; explore=`5c6554cc`; inspirations=`fcec3017`, `6e8c30be`

## Why this mutation
Acting on the beneficial insights to reduce excessive signal lag, I am replacing the slow 126-day momentum with a 21-day trend component and introducing an intraday reversal feature. This hybrid strategy preserves the proven structure of volatility-dampening while incorporating more responsive components to address the poor recency-weighted metrics.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.987) and signal_turnover_ann (31.3) indicate excessive smoothing. The factor is too rigid. Mutate DECAYLINEAR window from 20 to a smaller value (e.g., 5-10) to improve signal responsiveness.
- [policy_bias_optimization][beneficial][high]: The trend_quality component relies on a long 126-day window, contributing to low signal refresh. Introduce a short-term (5-21 day) component to capture faster regime shifts and improve recent performance (martin_recency -4.12).
- [policy_bias_optimization][beneficial][medium]: The component 'gap' is just RANK((o/prev_c)-1). Evaluate the interaction of overnight gaps vs intraday returns (intra_ret = close/open). Separating these adds information beyond the simple overnight gap index.

## Concrete changes from the parent
1. **Shortened the primary momentum window from 126 days to 21 days and reduced the DECAYLINEAR smoothing window from 20 to 8.** — High autocorrelation and turnover metrics suggest the factor was overly rigid; shortening these windows increases responsiveness to recent market regime shifts.
2. **Added an intraday reversal component defined as the negative RANK of the daily return (close/open - 1).** — MOEX liquid stocks exhibit strong mean reversion patterns; adding this feature exploits short-term microstructure frictions that simple momentum ignores.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7925c5fd.py
+++ child/4d17db06.py
@@ -1,35 +1,40 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR, SLOPE_T
+from helper import RANK, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary components for microstructure and macro-regime signals
+    # Unstacking primitives for cross-sectional processing
+    # c: close, o: open, h: high, l: low, v: volume
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    v = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    prev_c = c.shift(1)
 
-    # 1. Corwin-Schultz spread proxy: 2-day high-low log-ratio
-    # Measures transaction cost and liquidity risk; lower cost = higher signal quality
-    log_hl = (np.log(h / l))**2
-    spread = (log_hl + log_hl.shift(1)) / 4.0
-    
-    # 2. Momentum: 20-day slope of adjusted price to identify persistent trends
-    mom = SLOPE_T(c, 20)
-    
-    # 3. Macro-Conditioning: FX-regime alpha via USDRUB 60-day slope
-    # Captures regime-dependent performance shifts
-    fx_trend = SLOPE_T(usdrub, 60)
-    
-    # 4. Signal Construction: Multi-factor combination.
-    # We divide by (spread + 1e-9) to downweight names with high transaction costs.
-    # We multiply by (1.0 + fx_trend) to tilt momentum towards current macro-regimes.
-    # Using ZSCORE and RANK to force cross-sectional normalcy and mitigate outlier influence.
-    liquidity_adjusted_mom = mom / (spread + 1e-9)
-    raw_signal = RANK(liquidity_adjusted_mom) * (1.0 + fx_trend)
-    
-    # 5. Smoothing: Apply DECAYLINEAR to reduce turnover and align with information horizon
-    # Standardizing the decay window to 20 bars to balance responsiveness vs stability.
-    return DECAYLINEAR(raw_signal, 20)+    # 1. Trend Quality: Reduced lookback to 21 days (from 126) for faster regime capture
+    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
+    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
+    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
+    trend_quality = RANK(mom) / (vol_dampener + 1e-9)
+
+    # 2. Sentiment: Split into overnight gap and intraday reversal to capture microstructure friction
+    # Overnight: (Open/PrevClose) - 1. Intraday: (Close/Open) - 1. Negatively rank intraday for reversal.
+    gap = RANK((o / prev_c) - 1.0)
+    intraday_rev = -RANK((c / o) - 1.0)
+
+    # 3. Liquidity/Volume conviction:
+    # Using EMA volatility of log-volume to dampen signal churn.
+    log_vol = np.log1p(v)
+    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
+
+    # 4. Composite Signal:
+    # Combination of trend, sentiment components, and volume conviction.
+    # Using RANK ensures bounded distribution for additive interaction.
+    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)
+
+    # 5. Final smoothing: Reduced window from 20 to 8 to improve responsiveness
+    # DECAYLINEAR enforces signal persistence while minimizing churn.
+    return RANK(DECAYLINEAR(raw_signal, 8))
```

