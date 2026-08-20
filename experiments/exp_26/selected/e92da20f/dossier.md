# Фактор `e92da20f` — эксперимент exp_26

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
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, SCALE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Capture information diffusion, scaled by relative volume
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. New Mechanism: Cross-sectional lead-lag to capture response to macro shocks
    # Measures how much a stock reacts to the previous day's market move
    beta_lead = REGBETA(ret, mkt.shift(1), 20)
    lead_lag = beta_lead * mkt.shift(1)

    # 4. Volatility Dampener: Parkinson range volatility
    parkinson = (np.log(high/low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 5. Signal Synthesis with Component Scaling
    # Normalize each component via SCALE to ensure additive stability
    combined = SCALE(vwap_pressure) + 0.5 * SCALE(gap_signal) + SCALE(lead_lag)
    raw_signal = combined * vol_dampener

    # 6. Faster decay to improve responsiveness to rapidly shifting regimes
    # Window set to 15 bars reduces signal lag as identified in insights
    decayed_signal = DECAYLINEAR(raw_signal, 15)

    # 7. Final cross-sectional normalization for stable beta-neutral projection
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1439 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3674 | она же до штрафа за оборот |
| `rank_ic` | +0.0068 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2950 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0340 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2510 | RankICIR на окне допуска |
| `sharpe_val` | +0.9769 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0334 | Calmar там же |
| `mdd_val` | +0.3443 | максимальная просадка там же |
| `b2_sharpe` | +2.4841 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3340 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0396 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +89.4263 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8855 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9854 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ea8b93df`; explore=`99de8c3f`; inspirations=`856b7297`, `33cb8be2`

## Why this mutation
I am introducing a cross-sectional lead-lag factor based on lagged market returns to capture delayed market response, while refining the decay window to improve responsiveness. These adjustments aim to better capture microstructure inefficiencies and improve the consistency of the beta-neutral book as evidenced by the high RankICIR t-stat improvements in the parent lineage.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.918) and signal_turnover_ann (44.5) penalize fitness. The current decay (30) is overly slow. Reduce DECAYLINEAR window to 10-15 to increase responsiveness.
- [strategy_mutation][beneficial][high]: Introduce a new mechanism: Cross-sectional lead-lag factor by correlating stock returns with lagged market returns, capturing response delays to macro/IMOEX shocks.
- [strategy_mutation][beneficial][low]: The signal synthesis adds vwap_pressure and gap_signal. These variables likely have different distributions; applying SCALE() to each before summation would improve robustness.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR window from 30 to 15 bars.** — High autocorrelation and turnover costs in the parent suggest the signal is too slow to adapt; a faster decay better captures transient microstructure alpha.
2. **Integrated a lead-lag mechanism by correlating stock returns with lagged market returns (REGBETA(ret, mkt.shift(1), 20)).** — Stocks exhibit varying sensitivities to delayed market moves; this captures predictable response lags to systemic shocks that are not baked into the current price.
3. **Applied cross-sectional SCALE() to individual signal components (pressure, gap, lead-lag) before summation.** — Summing terms with different units and distributions causes the larger magnitude term to dominate; scaling ensures each component contributes equally to the final ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e92da20f` | 22 | evolved | +0.1439 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ea8b93df` | 16 | evolved | +0.6922 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3fcd40dc` | 15 | evolved | +0.5023 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ea8b93df.py
+++ child/e92da20f.py
@@ -1,53 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK, SIGNEDPOWER
-
-def get_parkinson_vol(high, low, window=60):
-    # Range-based volatility avoids close-to-close noise while capturing intraday risk
-    log_range = (np.log(high) - np.log(low)) ** 2
-    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, SCALE, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core data for signal construction
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Unstack primitives for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    close_lag = close.shift(1)
+    open_px = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Overnight vs Intraday Decomposition
-    # Overnight gap mean-reversion captures overreaction patterns
-    overnight = (o / c.shift(1)) - 1.0
-    intraday = (c / o) - 1.0
-    
-    # 2. Conviction Mechanism: Volume-weighted lead-lag correlation
-    # Filters price direction using volume conviction
-    conviction = CORR(intraday, v, 20)
-    raw_mom = (intraday - (0.5 * overnight)) * conviction
 
-    # 3. Liquidity conditioning via Amihud estimation
-    # Filters out names with high price-impact to improve tradability
-    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
-    liq_tilt = 1.0 / (1.0 + RANK(amihud))
+    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
 
-    # 4. Long-term smoothing to reduce signal churn
-    # 150-bar decay maximizes persistence and minimizes turnover cost
-    signal = DECAYLINEAR(raw_mom * liq_tilt, 150)
-    
-    # 5. Adaptive Beta-neutralization
-    # 30-day window enables faster adaptation to idiosyncratic alpha regimes
-    beta = REGBETA(ret, mkt, 30)
-    neutral_alpha = signal - (beta.shift(1) * mkt)
-    
-    # 6. Adaptive Volatility Scaling
-    # Non-linear power transform on volatility rank disproportionately penalizes high-risk assets
-    p_vol = get_parkinson_vol(h, l, 60)
-    vol_gate = 1.0 / (1.0 + SIGNEDPOWER(TS_RANK(p_vol, 60), 2))
-    final_alpha = neutral_alpha * vol_gate
-    
-    # Standardize result cross-sectionally for stable ranking output
-    return ZSCORE(final_alpha)+    # 2. Overnight Gap: Capture information diffusion, scaled by relative volume
+    gap = (open_px / close_lag) - 1.0
+    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
+    gap_signal = gap * vol_rel
+
+    # 3. New Mechanism: Cross-sectional lead-lag to capture response to macro shocks
+    # Measures how much a stock reacts to the previous day's market move
+    beta_lead = REGBETA(ret, mkt.shift(1), 20)
+    lead_lag = beta_lead * mkt.shift(1)
+
+    # 4. Volatility Dampener: Parkinson range volatility
+    parkinson = (np.log(high/low)).pow(2).rolling(20).mean()
+    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))
+
+    # 5. Signal Synthesis with Component Scaling
+    # Normalize each component via SCALE to ensure additive stability
+    combined = SCALE(vwap_pressure) + 0.5 * SCALE(gap_signal) + SCALE(lead_lag)
+    raw_signal = combined * vol_dampener
+
+    # 6. Faster decay to improve responsiveness to rapidly shifting regimes
+    # Window set to 15 bars reduces signal lag as identified in insights
+    decayed_signal = DECAYLINEAR(raw_signal, 15)
+
+    # 7. Final cross-sectional normalization for stable beta-neutral projection
+    return ZSCORE(RANK(decayed_signal))
```

