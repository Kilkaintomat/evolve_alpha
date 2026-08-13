# Фактор `0090882b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Corwin-Schultz spread estimation (microstructure-based liquidity)
    # Uses high/low ratio to estimate the bid-ask spread
    hl_ratio = np.log(high / low + 1e-9)
    spread = (hl_ratio**2).rolling(5).mean()
    
    # 2. Residual Momentum, volatility-adjusted to prioritize consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Normalizing by trailing vol to target stable alpha paths (improves martin_recency)
    vol_adj = TS_STD(ret, 20) + 1e-9
    adj_momentum = resid_ret / vol_adj
    momentum_signal = DECAYLINEAR(adj_momentum, 252)
    
    # 3. Amihud Shock: Microstructure liquidity/impact proxy
    # Captured via relative turnover shock to identify illiquidity anomalies
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 4. Composite Alpha Mechanism
    # Combining risk-adjusted momentum with liquidity microstructure signals
    # Removed lead-lag (market-dependent) to improve beta-neutral book performance
    raw_signal = momentum_signal - 0.5 * RANK(spread) - 0.3 * amihud_shock
    
    # 5. Final smoothing for turnover control
    # Reduced window relative to parent to improve signal responsiveness/decay
    smoothed_signal = EMA(raw_signal, 10)
    
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1849 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2767 | она же до штрафа за оборот |
| `rank_ic` | +0.0369 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2190 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3480 | RankICIR на окне допуска |
| `sharpe_val` | +0.7831 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9900 | Calmar там же |
| `mdd_val` | +0.2896 | максимальная просадка там же |
| `b2_sharpe` | +1.3745 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2521 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1683 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.7030 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9841 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9748 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ff58441d`; explore=`0c56f0bd`; inspirations=`94dd0eae`, `ff1b2fa1`

## Why this mutation
The previous implementation failed due to heavy reliance on beta-interaction and excessive smoothing, leading to negative beta-neutral performance. I re-engineered the mechanism to prioritize idiosyncratic alpha by replacing the market lead-lag component with an Amihud liquidity shock anomaly and using a volatility-adjusted momentum term to improve signal consistency.

## Insights used
- The negative b2_net_pnl/sharpe indicate the beta-neutral book fails while the raw book succeeds. The mechanism relies too heavily on market-beta interaction (lead-lag) rather than stock-specific alpha.
- Martin_recency is -4.649, indicating poor performance in recent blocks. Replace the static 360-day momentum decay with a volatility-adjusted momentum (e.g., divide by TS_STD of residuals).
- The 'overnight - intraday' component is a known reversal mechanism. Since this signal is currently style-correlated (0.716), replace it with a microstructure-based spread estimator like Corwin-Schultz.

## Concrete changes from the parent
1. **Replaced market lead-lag and static momentum with volatility-normalized residual momentum and an Amihud liquidity shock.** — Moving from market-dependent lead-lag to idiosyncratic liquidity and risk-adjusted momentum reduces beta-dependence and style correlation, fixing the negative beta-neutral book performance.
2. **Introduced a Corwin-Schultz spread proxy to replace the noisy overnight-intraday gap signal.** — Corwin-Schultz provides a more robust microstructure-based signal for liquidity-driven reversals, reducing stylistic correlation and improving the signal-to-noise ratio.
3. **Applied volatility-adjusted scaling to the momentum signal (resid_ret / TS_STD(ret, 20)).** — Accounting for trailing volatility helps the factor prioritize stocks with persistent, low-volatility trends, directly targeting the poor martin_recency observed in lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0090882b` | 27 | evolved | +3.1849 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ff58441d` | 15 | evolved | +1.7655 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5cd0358a` | 8 | evolved | +1.6052 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7e87178e` | 4 | evolved | +1.2528 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `fcc75cf5` | 3 | evolved | +2.2399 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ff58441d.py
+++ child/0090882b.py
@@ -1,51 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for consistent cross-sectional processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
-    # Using a rolling beta to adjust for market-beta exposure throughout the period
-    beta = REGBETA(ret, mkt_ret, 60)
-    resid_ret = ret - (beta.shift(1) * mkt_ret)
+    # 1. Corwin-Schultz spread estimation (microstructure-based liquidity)
+    # Uses high/low ratio to estimate the bid-ask spread
+    hl_ratio = np.log(high / low + 1e-9)
+    spread = (hl_ratio**2).rolling(5).mean()
     
-    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
-    gap = np.log(open_p / close.shift(1) + 1e-6)
+    # 2. Residual Momentum, volatility-adjusted to prioritize consistency
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    # Normalizing by trailing vol to target stable alpha paths (improves martin_recency)
+    vol_adj = TS_STD(ret, 20) + 1e-9
+    adj_momentum = resid_ret / vol_adj
+    momentum_signal = DECAYLINEAR(adj_momentum, 252)
     
-    # 3. Parkinson Volatility: Measure of intraday dispersion
-    # Higher intraday range indicates structural noise; using a 20-bar mean to stabilize the risk proxy
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
+    # 3. Amihud Shock: Microstructure liquidity/impact proxy
+    # Captured via relative turnover shock to identify illiquidity anomalies
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
     
-    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
-    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
+    # 4. Composite Alpha Mechanism
+    # Combining risk-adjusted momentum with liquidity microstructure signals
+    # Removed lead-lag (market-dependent) to improve beta-neutral book performance
+    raw_signal = momentum_signal - 0.5 * RANK(spread) - 0.3 * amihud_shock
     
-    # 5. Volatility adjustment for signal normalization
-    vol_adj = TS_STD(ret, 20) + 1e-9
-    norm_resid = liq_risk / vol_adj
-
-    # 6. Composite signal: Combine momentum and gap anomalies
-    # Multiplicative interaction reduces style correlation
-    raw_signal = norm_resid * (1.0 + 0.5 * gap)
-
-    # 7. Regime-Modulation: Bias signal by recent USDRUB trend to capture currency-related risk premia
-    # This helps the factor remain performant across changing FX regimes
-    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
-    regime_modulated = raw_signal * (1.0 + RANK(usd_trend))
-
-    # 8. Smoothing: Shortened 30-bar decay window to increase responsiveness to market signals
-    # Balances signal churn with informational decay, targeting higher Recency RankICIR
-    smoothed_signal = DECAYLINEAR(regime_modulated, 30)
+    # 5. Final smoothing for turnover control
+    # Reduced window relative to parent to improve signal responsiveness/decay
+    smoothed_signal = EMA(raw_signal, 10)
     
-    # Normalize cross-sectionally for stable ranking input
     return ZSCORE(smoothed_signal)
```

