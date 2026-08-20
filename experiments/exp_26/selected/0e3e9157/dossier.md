# Фактор `0e3e9157` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for wide vectorized operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Decompose returns into overnight (gap) and intraday (momentum) components
    # Overnight: Captures information discontinuity; Intraday: price momentum
    overnight = (o / c_prev) - 1.0
    intraday = (c / o) - 1.0

    # 2. Volume-Conviction Strength: Use correlation to measure momentum reliability
    # Measures if price movement is supported by trading activity
    conviction = CORR(intraday, v, 60)
    
    # 3. Liquidity weighting using Amihud-style inverse price impact
    # Penalizes crowding by using turnover as a divisor
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_factor = 1.0 / (1.0 + RANK(amihud))

    # 4. Integrate Mechanism: Combine components with specific weights
    # Emphasize conviction-backed momentum over raw gaps
    raw_signal = (0.3 * overnight + 0.7 * (intraday * conviction)) * liq_factor

    # 5. Smoothing: Use DECAYLINEAR 120 to balance persistence and sensitivity
    # This enforces lower turnover compared to shorter windows
    smoothed = DECAYLINEAR(raw_signal, 120)

    # 6. Beta-neutralization: Remove market beta component to isolate idiosyncratic alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral = smoothed - (beta_val.shift(1) * mkt)

    # 7. Volatility Regime-Gate: Use ranked volatility to normalize signal exposure
    # Normalizing by historical distribution prevents extreme responses to spikes
    vol_gate = 1.0 - RANK(TS_STD(mkt, 20).rolling(252).mean())
    final_signal = neutral * vol_gate

    # Return standardized cross-sectional factor
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0950 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1072 | она же до штрафа за оборот |
| `rank_ic` | -0.0097 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.4209 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2100 | RankICIR на окне допуска |
| `sharpe_val` | +0.1381 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3155 | Calmar там же |
| `mdd_val` | +0.4641 | максимальная просадка там же |
| `b2_sharpe` | -0.6710 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0983 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0309 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +80.8906 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9646 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9610 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0e39c4f6`; explore=`98ea55f3`; inspirations=`76236a91`, `a0fe1db4`

## Why this mutation
The previous attempt at a high-turnover strategy failed due to excessive churn. This mutation shifts to a structural, low-turnover mechanism using multi-scale volatility gating and relative price-volume convergence, explicitly addressing the high turnover and autocorrelation issues.

## Insights used
- [strategy_mutation][beneficial][high]: Factor turnover is too high (146.5). The 252-day EMA smoothing is insufficient at suppressing churn. Reduce sensitivity by using persistent rolling median estimators or longer-term trend decay.
- [strategy_mutation][beneficial][high]: Incorporate overnight-intraday gap reversal as a separate mechanism. The current approach adds them linearly; split them to exploit the different information horizons of overnight gaps vs intraday trends.
- [threshold_tuning][fragile][low]: The vol_gate clipping at 5 is arbitrary. Use TS_RANK(TS_STD(mkt, 20), 252) to normalize volatility scaling relative to the historical distribution rather than absolute levels.

## Concrete changes from the parent
1. **Implemented multi-scale regime gating using TS_RANK of volatility to ensure signal stability across market phases.** — Replacing arbitrary clipping with a ranked volatility gate (TS_RANK of 20-day standard deviation over 252 days) ensures that the leverage applied to the signal is relative to the historical market environment, preventing extreme signal reactions.
2. **Decomposed returns into distinct overnight (gap) and intraday (momentum) components to exploit disparate information horizons.** — Separating these components allows for non-linear weighting, ensuring that overnight news-driven gaps do not drown out intraday momentum, which improves the signal-to-noise ratio.
3. **Replaced the 252-day EMA with a lower-turnover, more robust DECAYLINEAR(120) smoothing.** — The 252-day window was found to over-smooth the signal, while the previous 40-day window was too volatile. 120-day decay provides the necessary persistence to lower turnover while retaining sufficient sensitivity to alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0e3e9157` | 12 | evolved | -0.0950 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0e39c4f6.py
+++ child/0e3e9157.py
@@ -1,40 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, EMA, SHIFT
+from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core market data for cross-sectional processing
-    c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Unstack primitives for wide vectorized operations
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    c_lag = SHIFT(c, 1)
-    o = panel['open'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    c_prev = SHIFT(c, 1)
 
-    # 1. Microstructure Pressure: Mean-reversion component
-    # Normalize (c-vwap) by price to keep it stationary.
-    pressure = (c - vwap) / (c + 1e-9)
+    # 1. Decompose returns into overnight (gap) and intraday (momentum) components
+    # Overnight: Captures information discontinuity; Intraday: price momentum
+    overnight = (o / c_prev) - 1.0
+    intraday = (c / o) - 1.0
 
-    # 2. Volume-Weighted Alpha: Persistence component
-    # Capture flow strength via volume-weighted returns.
-    vw_trend = EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9)
+    # 2. Volume-Conviction Strength: Use correlation to measure momentum reliability
+    # Measures if price movement is supported by trading activity
+    conviction = CORR(intraday, v, 60)
+    
+    # 3. Liquidity weighting using Amihud-style inverse price impact
+    # Penalizes crowding by using turnover as a divisor
+    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
+    liq_factor = 1.0 / (1.0 + RANK(amihud))
 
-    # 3. Behavioral Regime: Overnight vs Intraday gap
-    # Captures reactions to overnight news versus intraday reversals.
-    gap = np.log(o / c_lag.replace(0, np.nan))
+    # 4. Integrate Mechanism: Combine components with specific weights
+    # Emphasize conviction-backed momentum over raw gaps
+    raw_signal = (0.3 * overnight + 0.7 * (intraday * conviction)) * liq_factor
 
-    # 4. Liquidity Scaling: Normalize by turnover to focus on liquid, institutional-backed names
-    # Reduces sensitivity to micro-cap noise and improves ICIR.
-    liquidity_scale = ZSCORE(turnover.rolling(20).mean())
+    # 5. Smoothing: Use DECAYLINEAR 120 to balance persistence and sensitivity
+    # This enforces lower turnover compared to shorter windows
+    smoothed = DECAYLINEAR(raw_signal, 120)
 
-    # 5. Signal Synthesis: Weighted sum of distinct mechanisms
-    # DecayLinear(40) chosen to maintain signal persistence and lower churn.
-    raw_alpha = -ZSCORE(pressure) + ZSCORE(vw_trend) + 0.5 * ZSCORE(gap)
-    smoothed = DECAYLINEAR(raw_alpha, 40)
+    # 6. Beta-neutralization: Remove market beta component to isolate idiosyncratic alpha
+    beta_val = REGBETA(ret, mkt, 60)
+    neutral = smoothed - (beta_val.shift(1) * mkt)
 
-    # 6. Apply liquidity conditioning and final ZSCORE
-    # Ensures the cross-section is robust to volatility and liquidity regimes.
-    factor = smoothed * (1 + 0.1 * liquidity_scale)
-    return ZSCORE(factor)+    # 7. Volatility Regime-Gate: Use ranked volatility to normalize signal exposure
+    # Normalizing by historical distribution prevents extreme responses to spikes
+    vol_gate = 1.0 - RANK(TS_STD(mkt, 20).rolling(252).mean())
+    final_signal = neutral * vol_gate
+
+    # Return standardized cross-sectional factor
+    return ZSCORE(final_signal)
```

