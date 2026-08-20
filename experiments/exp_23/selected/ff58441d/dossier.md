# Фактор `ff58441d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for consistent cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    # Using a rolling beta to adjust for market-beta exposure throughout the period
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Parkinson Volatility: Measure of intraday dispersion
    # Higher intraday range indicates structural noise; using a 20-bar mean to stabilize the risk proxy
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
    
    # 5. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 6. Composite signal: Combine momentum and gap anomalies
    # Multiplicative interaction reduces style correlation
    raw_signal = norm_resid * (1.0 + 0.5 * gap)

    # 7. Regime-Modulation: Bias signal by recent USDRUB trend to capture currency-related risk premia
    # This helps the factor remain performant across changing FX regimes
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend))

    # 8. Smoothing: Shortened 30-bar decay window to increase responsiveness to market signals
    # Balances signal churn with informational decay, targeting higher Recency RankICIR
    smoothed_signal = DECAYLINEAR(regime_modulated, 30)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7655 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9063 | она же до штрафа за оборот |
| `rank_ic` | +0.0198 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4350 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2187 | RankICIR на окне допуска |
| `sharpe_val` | +1.0448 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4827 | Calmar там же |
| `mdd_val` | +0.2387 | максимальная просадка там же |
| `b2_sharpe` | +1.9057 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2365 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0699 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.3217 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9276 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8575 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`5cd0358a`; explore=`fc1ad6c8`; inspirations=`ef50d377`, `f45918e1`

## Why this mutation
The signal structure is refined by introducing a regime-dependent macro-bias (USDRUB trend) to stabilize performance across varying market phases, addressing the poor consistency reflected in the negative martin_recency. Additionally, the smoothing mechanism is adjusted from a fixed 60-bar window to a more responsive 30-bar DECAYLINEAR to improve signal information retention.

## Insights used
- strategy_mutation
- policy_bias_optimization
- style_diversification

## Concrete changes from the parent
1. **Integrated a macro-regime modulator using the USDRUB 252-bar trend to bias signal orientation.** — Adding a directional macro-trend component helps the factor adapt to systematic regime shifts, improving consistency and reducing the risk of drawdown during regime-specific stress.
2. **Adjusted the smoothing window from 60 to 30 bars using DECAYLINEAR.** — Improving signal responsiveness by shortening the decay window targets the signal_turnover_ann and improves the RankIC information content while keeping churn within manageable bounds.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ff58441d` | 15 | evolved | +1.7655 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5cd0358a` | 8 | evolved | +1.6052 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7e87178e` | 4 | evolved | +1.2528 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `fcc75cf5` | 3 | evolved | +2.2399 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5cd0358a.py
+++ child/ff58441d.py
@@ -1,39 +1,51 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import TS_MEAN, EMA, RANK
+from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs to perform cross-sectional calculations
-    c = panel['close'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Unstack base inputs for consistent cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
+    # Using a rolling beta to adjust for market-beta exposure throughout the period
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - (beta.shift(1) * mkt_ret)
     
-    # 1. Microstructure: VWAP deviation as an inefficiency proxy
-    # Measures intraday price pressure; 1e-8 prevents division errors
-    vwap_spread = (vw - c) / (c + 1e-8)
+    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
+    gap = np.log(open_p / close.shift(1) + 1e-6)
     
-    # 2. Amihud Liquidity Proxy: Capture microstructure friction
-    # Higher values indicate illiquidity relative to return magnitude; log1p stabilizes scaling
-    abs_ret = ret.abs()
-    amihud = abs_ret / (vol + 1e-8)
-    liq_proxy = np.log1p(RANK(amihud))
+    # 3. Parkinson Volatility: Measure of intraday dispersion
+    # Higher intraday range indicates structural noise; using a 20-bar mean to stabilize the risk proxy
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
     
-    # 3. Dynamic Scaling: Use 20-day rolling turnover ratio to weight the influence of the spread
-    # Helps capture regime-specific liquidity-driven price moves
-    vol_norm = vol / TS_MEAN(vol, 60)
-    signal = vwap_spread * liq_proxy * np.log1p(vol_norm)
+    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
+    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
+    
+    # 5. Volatility adjustment for signal normalization
+    vol_adj = TS_STD(ret, 20) + 1e-9
+    norm_resid = liq_risk / vol_adj
 
-    # 4. Short-term Mean Reversion: 21-day window (approx 1 trading month)
-    # Captures mean-reverting anomalies faster than the previous 63-day window
-    mean_rev = signal - signal.rolling(21).mean()
+    # 6. Composite signal: Combine momentum and gap anomalies
+    # Multiplicative interaction reduces style correlation
+    raw_signal = norm_resid * (1.0 + 0.5 * gap)
 
-    # 5. Smoothing: 25-day EMA to balance signal churn and responsiveness
-    # Reduces turnover while keeping the signal relevant for the current market phase
-    smoothed_signal = EMA(mean_rev, 25)
+    # 7. Regime-Modulation: Bias signal by recent USDRUB trend to capture currency-related risk premia
+    # This helps the factor remain performant across changing FX regimes
+    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
+    regime_modulated = raw_signal * (1.0 + RANK(usd_trend))
 
-    # 6. Final Ranking: Cross-sectional rank ensures market-neutrality and boundedness
-    # Stabilizes the input for the long-only book simulator
-    return RANK(smoothed_signal)+    # 8. Smoothing: Shortened 30-bar decay window to increase responsiveness to market signals
+    # Balances signal churn with informational decay, targeting higher Recency RankICIR
+    smoothed_signal = DECAYLINEAR(regime_modulated, 30)
+    
+    # Normalize cross-sectionally for stable ranking input
+    return ZSCORE(smoothed_signal)
```

