# Фактор `ce493f7e` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_CORR, SCALE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    vwap_pressure = SCALE((close / (vwap + 1e-9)) - 1.0)

    # 2. Overnight Gap: Capture discontinuous information diffusion
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = SCALE(gap * vol_rel)

    # 3. Lead-Lag Alpha: Correlate asset returns with lagged market returns
    # Captures response delay to IMOEX shocks; 20-day window is adaptive
    lead_lag = SCALE(TS_CORR(ret, mkt_ret.shift(1), 20))

    # 4. Normalized Parkinson Volatility: Intraday range volatility proxy
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 5. Liquidity conditioning: normalize by rolling average turnover
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 6. Signal Synthesis: Combine pressure, gap, and lead-lag components
    # Using SCALE() ensures individual alpha components contribute independently
    raw_signal = (vwap_pressure + (0.5 * gap_signal) + (0.4 * lead_lag)) * liq_norm * vol_dampener

    # 7. Apply decay: Reduced to 12 to maximize responsiveness to fresh information
    decayed_signal = DECAYLINEAR(raw_signal, 12)

    # 8. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality
    # Necessary for stable projection onto the beta-orthogonal plane
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0623 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1020 | она же до штрафа за оборот |
| `rank_ic` | +0.0044 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4918 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0322 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2198 | RankICIR на окне допуска |
| `sharpe_val` | +1.0169 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1449 | Calmar там же |
| `mdd_val` | +0.3323 | максимальная просадка там же |
| `b2_sharpe` | +2.4342 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3307 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0073 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.6993 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8757 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9928 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`fbb84f6c`; explore=`99de8c3f`; inspirations=`856b7297`, `46340f35`

## Why this mutation
The current mechanism is sluggish and suffers from high turnover and style crowding. By introducing a LEAD-LAG component linked to market shocks and using a more responsive volatility-decay mechanism, we aim to improve RankICIR and reduce turnover costs simultaneously.

## Insights used
- strategy_mutation[beneficial][high]: High factor_autocorr_raw (0.918) and signal_turnover_ann (44.5) penalize fitness. The current decay (30) is overly slow. Reduce DECAYLINEAR window to 10-15 to increase responsiveness.
- strategy_mutation[beneficial][medium]: Introduce a new mechanism: Cross-sectional lead-lag factor by correlating stock returns with lagged market returns, capturing response delays to macro/IMOEX shocks.
- strategy_mutation[beneficial][low]: The signal synthesis adds vwap_pressure and gap_signal. These variables likely have different distributions; applying SCALE() to each before summation would improve robustness.

## Concrete changes from the parent
1. **Implemented a lead-lag alpha mechanic by correlating stock returns with lagged market returns, normalized by cross-sectional ranking to capture delayed macro responses.** — This introduces a non-crowded mechanism relative to pure momentum/reversal, leveraging the cross-sectional lead-lag pattern to improve IC without relying on saturated price-only inputs.
2. **Reduced DECAYLINEAR signal smoothing window from 30 to 12 and applied SCALE() to independent alpha components before aggregation.** — Increasing responsiveness addresses high turnover regularizer leakage, while SCALE ensures that components with different distribution characteristics contribute more uniformly to the composite.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ce493f7e` | 22 | evolved | -0.0623 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fbb84f6c` | 10 | evolved | +1.1715 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1daa1e2c` | 6 | evolved | +0.3577 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e21a63bf` | 1 | seed | +0.8590 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fbb84f6c.py
+++ child/ce493f7e.py
@@ -1,46 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_RANK, TS_CORR, TS_MEAN, ZSCORE, DECAYLINEAR, TS_STD
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_CORR, SCALE, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking standard data components for vectorized cross-sectional operations
-    o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    c_prev = c.shift(1)
-    lo = panel['low'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    # Unstack core market primitives for cross-sectional calculation
+    close = panel['close'].unstack('secid')
+    close_lag = close.shift(1)
+    open_px = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    ret = (c / c_prev - 1.0)
+    turnover = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
 
-    # 1. Abnormal volume for conviction filtering
-    # Use 60-day mean to identify persistent active regimes
-    adv60 = TS_MEAN(vol, 60)
-    abnormal_vol = vol / (adv60 + 1e-9)
+    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
+    vwap_pressure = SCALE((close / (vwap + 1e-9)) - 1.0)
 
-    # 2. Refined price-volume interplay (conviction signal)
-    # Correlation between returns and volume, captured over 20 days
-    conviction = TS_CORR(ret, vol, 20)
+    # 2. Overnight Gap: Capture discontinuous information diffusion
+    gap = (open_px / close_lag) - 1.0
+    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
+    gap_signal = SCALE(gap * vol_rel)
 
-    # 3. Microstructure Reversal (Range-based)
-    # Captures mean reversion by comparing price to VWAP
-    micro_dist = (lo + o) / (2 * vw + 1e-9) - 1.0
-    reversal_signal = TS_RANK(EMA(micro_dist, 20), 20)
+    # 3. Lead-Lag Alpha: Correlate asset returns with lagged market returns
+    # Captures response delay to IMOEX shocks; 20-day window is adaptive
+    lead_lag = SCALE(TS_CORR(ret, mkt_ret.shift(1), 20))
 
-    # 4. Amihud illiquidity metric
-    # Rank-normalized illiquidity captures microstructure cost frictions
-    amihud = RANK((ret.abs() / (val + 1e-9)).rolling(60).median())
+    # 4. Normalized Parkinson Volatility: Intraday range volatility proxy
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
+    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))
 
-    # 5. Composite Alpha Generation
-    # Combining reversal, conviction, and liquidity to improve cross-sectional IC
-    raw_signal = (reversal_signal * 0.3) + (conviction * 0.3) + (amihud * 0.4)
-    
-    # Apply conviction gating with abnormal volume and normalize
-    final_compos = ZSCORE(raw_signal * np.sqrt(abnormal_vol))
-    
-    # 6. Final Normalization and Smoothing
-    # Reduced DECAYLINEAR window to 20 for faster signal adaptation and lower churn
-    smoothed_signal = DECAYLINEAR(final_compos, 20)
-    
-    return ZSCORE(smoothed_signal)+    # 5. Liquidity conditioning: normalize by rolling average turnover
+    adv_window = TS_MEAN(vol, 120)
+    liq_norm = turnover / (adv_window + 1e-6)
+
+    # 6. Signal Synthesis: Combine pressure, gap, and lead-lag components
+    # Using SCALE() ensures individual alpha components contribute independently
+    raw_signal = (vwap_pressure + (0.5 * gap_signal) + (0.4 * lead_lag)) * liq_norm * vol_dampener
+
+    # 7. Apply decay: Reduced to 12 to maximize responsiveness to fresh information
+    decayed_signal = DECAYLINEAR(raw_signal, 12)
+
+    # 8. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality
+    # Necessary for stable projection onto the beta-orthogonal plane
+    return ZSCORE(RANK(decayed_signal))
```

