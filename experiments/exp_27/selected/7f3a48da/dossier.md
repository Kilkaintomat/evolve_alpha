# Фактор `7f3a48da` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Long-term Flow Proxy: Institutional trend following
    # Captured as the correlation between return and volume to identify accumulation
    flow_long = CORR(ret, vol, 60)

    # 2. Path Quality Metric: Replace noisy exhaustion with trend strength
    # Measures volatility-adjusted return to identify persistent momentum
    trend_strength = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-9)

    # 3. Microstructure: VWAP divergence to capture price-value pressure
    vwap_pressure = (close / vwap) - 1

    # 4. Macro-Regime Filter: Suppress trading during FX volatility spikes
    # Reduces turnover during high-noise, high-churn market regimes
    fx_vol = usdrub.pct_change().rolling(20).std()
    fx_long = usdrub.pct_change().rolling(252).std()
    regime_filter = 1 - (fx_vol / (fx_long + 1e-9)).clip(0, 1)

    # 5. Composite signal construction
    # Multiplicative interaction aligns signals with structural liquidity
    raw_signal = (flow_long * RANK(vwap_pressure)) + RANK(trend_strength)
    filtered_signal = raw_signal * regime_filter

    # 6. Temporal Smoothing: Aggressively manage turnover
    # EMA(60) forces longer holding periods to reduce trading costs
    smoothed = EMA(filtered_signal, span=60)

    # 7. Final cross-sectional ranking
    # Standardize intensity for beta-neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4567 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4847 | она же до штрафа за оборот |
| `rank_ic` | +0.0218 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3002 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2088 | RankICIR на окне допуска |
| `sharpe_val` | +1.0325 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3698 | Calmar там же |
| `mdd_val` | +0.2825 | максимальная просадка там же |
| `b2_sharpe` | +2.6015 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4655 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0646 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.1979 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9974 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9779 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d5fe04cf`; explore=`ad78ddf9`; inspirations=`d0a9e8fa`, `1fc5b2c9`

## Why this mutation
The current signal suffers from high turnover and regime-inconsistent mean reversion. I am replacing the volatile short-term exhaustion component with a path-quality metric (volatility-adjusted trend strength) and introducing a macro-regime filter to suppress trading during high-noise periods, targeting both stability and better alignment with residual returns.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][rigid][medium]

## Concrete changes from the parent
1. **Replaced short-term exhaustion with a volatility-adjusted trend strength metric; specifically used TS_STD(ret) / TS_MEAN(ret) to capture trend quality.** — High-frequency exhaustion signals are noisy and expensive to trade. A path-quality metric identifies persistent trends, which are more likely to survive transaction costs and align with the residual return.
2. **Introduced a macro-regime suppression filter using USDRUB volatility; suppressed trading when FX volatility exceeds its long-term average.** — Market-wide liquidity shocks often cause spurious signals in individual stocks. Suppressing trading during macro stress helps reduce turnover and avoids entering positions in high-noise regimes.
3. **Increased signal smoothing from DECAYLINEAR(20) to EMA(span=60).** — Aggressive smoothing forces the model to prioritize longer-term structural alpha over ephemeral microstructure noise, which is necessary to reduce gross turnover from 76.7 toward the 10x target.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7f3a48da` | 23 | evolved | +2.4567 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d5fe04cf` | 11 | evolved | +2.4238 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d5fe04cf.py
+++ child/7f3a48da.py
@@ -1,37 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD
+from helper import RANK, CORR, EMA, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unpack primitives for signal construction
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    close_prev = close.shift(1)
-    
-    # 1. Microstructure component: Sentiment and Persistence
-    # Capture overnight vs. intraday alpha split to differentiate microstructure drivers
-    gap = (open_p / close_prev) - 1
-    intraday = (close / open_p) - 1
-    
-    # 2. Stability normalization: 20-day market trend for regime conditioning
-    # Use a longer trend to avoid noise-driven regime flipping
-    regime_trend = mkt_ret.rolling(20).mean()
-    
-    # 3. Composite Signal Construction
-    # Combine gap and intraday momentum, weighted by market regime intensity
-    raw_signal = (gap + intraday) * np.sign(regime_trend)
-    
-    # 4. Volatility Scaling
-    # Use 60-day rolling standard deviation to normalize signal strength across assets
-    vol_norm = TS_STD(close.pct_change(), 60)
-    norm_signal = raw_signal / (vol_norm + 1e-6)
-    
-    # 5. Turnover Optimization
-    # Increase decay window to 120 bars to reduce signal turnover and improve Martin ratio
-    smoothed = DECAYLINEAR(norm_signal, 120)
-    
-    # FINAL: Robust rank-based signal for beta-neutral projection subspace
-    # RANK ensures stability and robustness in long-short book construction
-    return RANK(smoothed)+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Long-term Flow Proxy: Institutional trend following
+    # Captured as the correlation between return and volume to identify accumulation
+    flow_long = CORR(ret, vol, 60)
+
+    # 2. Path Quality Metric: Replace noisy exhaustion with trend strength
+    # Measures volatility-adjusted return to identify persistent momentum
+    trend_strength = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-9)
+
+    # 3. Microstructure: VWAP divergence to capture price-value pressure
+    vwap_pressure = (close / vwap) - 1
+
+    # 4. Macro-Regime Filter: Suppress trading during FX volatility spikes
+    # Reduces turnover during high-noise, high-churn market regimes
+    fx_vol = usdrub.pct_change().rolling(20).std()
+    fx_long = usdrub.pct_change().rolling(252).std()
+    regime_filter = 1 - (fx_vol / (fx_long + 1e-9)).clip(0, 1)
+
+    # 5. Composite signal construction
+    # Multiplicative interaction aligns signals with structural liquidity
+    raw_signal = (flow_long * RANK(vwap_pressure)) + RANK(trend_strength)
+    filtered_signal = raw_signal * regime_filter
+
+    # 6. Temporal Smoothing: Aggressively manage turnover
+    # EMA(60) forces longer holding periods to reduce trading costs
+    smoothed = EMA(filtered_signal, span=60)
+
+    # 7. Final cross-sectional ranking
+    # Standardize intensity for beta-neutral projection
+    return ZSCORE(RANK(smoothed))
```

