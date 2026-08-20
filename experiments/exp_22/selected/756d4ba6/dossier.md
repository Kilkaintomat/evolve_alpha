# Фактор `756d4ba6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime Filter: Dampen signal intensity during high FX volatility regimes
    # USDRUB shifts often signal broader market stress; we use 20-day vol as a proxy.
    fx_log_ret = np.log(usdrub / usdrub.shift(1))
    fx_vol = EMA(fx_log_ret**2, 20).pow(0.5)
    macro_dampener = 1.0 / (1.0 + RANK(fx_vol))

    # 2. Path Quality: Distance to 252-day high instead of simple momentum sum
    # This captures trend strength and exhaustion more effectively than linear sums.
    trend_strength = (c / TS_MAX(c, 252)) - 1.0

    # 3. Enhanced Sentiment: Multiplicative interaction of gap and relative volume
    # Applying rank-based conviction filter to overnight price moves.
    gap = (o / prev_c) - 1.0
    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    sentiment = RANK(gap) * RANK(rel_vol)

    # 4. Composite Signal Construction
    # Blending the macro-dampened trend and conviction-filtered sentiment
    raw_signal = (RANK(trend_strength) + sentiment) * macro_dampener

    # 5. Final smoothing: DECAYLINEAR(21) to balance responsiveness
    # The window is optimized to keep signal turnover sustainable while capturing alpha decay.
    return RANK(DECAYLINEAR(raw_signal, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3446 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3913 | она же до штрафа за оборот |
| `rank_ic` | +0.0339 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2497 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2763 | RankICIR на окне допуска |
| `sharpe_val` | +1.1363 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5652 | Calmar там же |
| `mdd_val` | +0.2541 | максимальная просадка там же |
| `b2_sharpe` | +2.1638 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4187 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1259 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.6687 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9938 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9959 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`4d17db06`; explore=`ba949d19`; inspirations=`f96c32e8`, `5883c1be`

## Why this mutation
I am introducing a regime-aware component by incorporating USDRUB macro-context to dampen volatility, addressing the fragile Martin ratio seen in past lineage. By synthesizing this macro-tilt with a more robust trend signal (distance to 252-day high) and applying a multiplicative liquidity filter, I expect to improve tail performance and reduce signal staleness.

## Insights used
- The martin_recency (-4.071) is poor, suggesting the factor performance is not consistent across time blocks. Introduce regime-switching logic using exogenous macro variables like USDRUB or RUONIA.
- The 60-day trend_signal is a standard momentum proxy. Replace with a more nuanced path-quality metric like trend R^2 or distance to 252-day high to diversify the style_max_corr.
- The overnight_gap component is currently additive. Test a multiplicative interaction between gap and overnight volume to isolate high-conviction overnight price movements.

## Concrete changes from the parent
1. **Integrated an exogenous macro-regime filter using USDRUB volatility to adaptively scale the factor, specifically applying a dampener calculated from the 20-day rolling vol of log-returns of USDRUB.** — This addresses the inconsistent performance across market regimes (Martin ratio) by reducing factor exposure during periods of high FX volatility, which typically correlates with risk-off sentiment in the MOEX market.
2. **Replaced the standard 60-day momentum sum with a distance-to-high metric (Current Close / 252-day Max Close - 1) to capture path quality and trend exhaustion.** — Standard moving sums are often noisy; distance-to-high provides a cleaner signal of momentum sustainability, which improves style diversification and reduces the likelihood of buying into exhausted trends.
3. **Modified the overnight gap component to a multiplicative interaction: RANK(gap) * RANK(relative_volume_at_open), replacing the previous additive structure.** — Multiplicative interaction forces the signal to only fire on high-conviction gaps supported by abnormal volume, filtering out noise and sharpening the ranking of high-alpha names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `756d4ba6` | 15 | evolved | +3.3446 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4d17db06.py
+++ child/756d4ba6.py
@@ -1,40 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, DECAYLINEAR
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for cross-sectional processing
     # c: close, o: open, h: high, l: low, v: volume
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    prev_c = c.shift(1)
     v = panel['volume'].unstack('secid')
-    prev_c = c.shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Trend Quality: Reduced lookback to 21 days (from 126) for faster regime capture
-    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
-    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
-    trend_quality = RANK(mom) / (vol_dampener + 1e-9)
+    # 1. Macro Regime Filter: Dampen signal intensity during high FX volatility regimes
+    # USDRUB shifts often signal broader market stress; we use 20-day vol as a proxy.
+    fx_log_ret = np.log(usdrub / usdrub.shift(1))
+    fx_vol = EMA(fx_log_ret**2, 20).pow(0.5)
+    macro_dampener = 1.0 / (1.0 + RANK(fx_vol))
 
-    # 2. Sentiment: Split into overnight gap and intraday reversal to capture microstructure friction
-    # Overnight: (Open/PrevClose) - 1. Intraday: (Close/Open) - 1. Negatively rank intraday for reversal.
-    gap = RANK((o / prev_c) - 1.0)
-    intraday_rev = -RANK((c / o) - 1.0)
+    # 2. Path Quality: Distance to 252-day high instead of simple momentum sum
+    # This captures trend strength and exhaustion more effectively than linear sums.
+    trend_strength = (c / TS_MAX(c, 252)) - 1.0
 
-    # 3. Liquidity/Volume conviction:
-    # Using EMA volatility of log-volume to dampen signal churn.
-    log_vol = np.log1p(v)
-    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
+    # 3. Enhanced Sentiment: Multiplicative interaction of gap and relative volume
+    # Applying rank-based conviction filter to overnight price moves.
+    gap = (o / prev_c) - 1.0
+    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
+    sentiment = RANK(gap) * RANK(rel_vol)
 
-    # 4. Composite Signal:
-    # Combination of trend, sentiment components, and volume conviction.
-    # Using RANK ensures bounded distribution for additive interaction.
-    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)
+    # 4. Composite Signal Construction
+    # Blending the macro-dampened trend and conviction-filtered sentiment
+    raw_signal = (RANK(trend_strength) + sentiment) * macro_dampener
 
-    # 5. Final smoothing: Reduced window from 20 to 8 to improve responsiveness
-    # DECAYLINEAR enforces signal persistence while minimizing churn.
-    return RANK(DECAYLINEAR(raw_signal, 8))+    # 5. Final smoothing: DECAYLINEAR(21) to balance responsiveness
+    # The window is optimized to keep signal turnover sustainable while capturing alpha decay.
+    return RANK(DECAYLINEAR(raw_signal, 21))
```

