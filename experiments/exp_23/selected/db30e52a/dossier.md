# Фактор `db30e52a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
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
    # Utilizing a rolling beta to adjust for market-beta exposure; lagged to prevent look-ahead bias
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Parkinson Volatility: Measure of intraday dispersion
    # Intraday range captures structural noise better than return-based standard deviation
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 4. Liquidity-Risk Premium: Normalize resid return by turnover and Parkinson range
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
    
    # 5. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 6. Composite signal: Multiplicative interaction between momentum and gap anomalies
    raw_signal = norm_resid * (1.0 + 0.5 * gap)

    # 7. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
    # This dampens the impact during low-volatility currency regimes
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    fx_vol = TS_STD(usdrub.pct_change(), 252) + 1e-9
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))

    # 8. Smoothing: Extended 90-bar window to reduce turnover costs and improve persistence
    # Balancing signal responsiveness with informational decay to optimize RankICIR
    smoothed_signal = DECAYLINEAR(regime_modulated, 90)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3151 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3739 | она же до штрафа за оборот |
| `rank_ic` | +0.0265 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9689 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1867 | RankICIR на окне допуска |
| `sharpe_val` | +0.0509 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5048 | Calmar там же |
| `mdd_val` | +0.2732 | максимальная просадка там же |
| `b2_sharpe` | +1.0044 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1077 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0934 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.5125 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9801 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6163 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`ff58441d`; explore=`b1c7bf58`; inspirations=`e6e8cf89`, `f145e0c5`

## Why this mutation
I am combining the robust residual momentum mechanism with improved signal stabilization. By extending the decay window and introducing a volatility-weighted macro-tilt, I aim to lower turnover costs while maintaining the structural alpha captured by the Parkinson range and residual returns.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (56.3) is high, dragging fitness due to regularizer. Increase decay window of DECAYLINEAR from 30 to 60+ to stabilize rank autocorrelation and reduce turnover costs.
- [strategy_mutation][beneficial][medium]: Regime modulation by USDRUB trend shows potential but might be noisy. Introduce a volatility-scaling term to the USD_trend (e.g., RANK(usd_trend) / TS_STD(usdrub, 252)) to dampen impact during low-FX volatility regimes.

## Concrete changes from the parent
1. **Increased decay window for the signal smoothing function (DECAYLINEAR) from 30 to 90 bars.** — This change directly addresses the high turnover penalty observed in the parent program, smoothing the alpha signal to reduce churn while preserving persistent momentum trends.
2. **Normalized the USDRUB trend modulation by the rolling 252-day standard deviation of the currency pair.** — This prevents the macro-tilt from overreacting during periods of low absolute volatility in the USDRUB, providing a more stable regime-aware weighting factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `db30e52a` | 16 | evolved | +2.3151 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ff58441d` | 15 | evolved | +1.7655 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5cd0358a` | 8 | evolved | +1.6052 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7e87178e` | 4 | evolved | +1.2528 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `fcc75cf5` | 3 | evolved | +2.2399 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ff58441d.py
+++ child/db30e52a.py
@@ -15,7 +15,7 @@
     usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
-    # Using a rolling beta to adjust for market-beta exposure throughout the period
+    # Utilizing a rolling beta to adjust for market-beta exposure; lagged to prevent look-ahead bias
     beta = REGBETA(ret, mkt_ret, 60)
     resid_ret = ret - (beta.shift(1) * mkt_ret)
     
@@ -23,29 +23,29 @@
     gap = np.log(open_p / close.shift(1) + 1e-6)
     
     # 3. Parkinson Volatility: Measure of intraday dispersion
-    # Higher intraday range indicates structural noise; using a 20-bar mean to stabilize the risk proxy
+    # Intraday range captures structural noise better than return-based standard deviation
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
     range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
     
-    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
+    # 4. Liquidity-Risk Premium: Normalize resid return by turnover and Parkinson range
     liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
     
     # 5. Volatility adjustment for signal normalization
     vol_adj = TS_STD(ret, 20) + 1e-9
     norm_resid = liq_risk / vol_adj
 
-    # 6. Composite signal: Combine momentum and gap anomalies
-    # Multiplicative interaction reduces style correlation
+    # 6. Composite signal: Multiplicative interaction between momentum and gap anomalies
     raw_signal = norm_resid * (1.0 + 0.5 * gap)
 
-    # 7. Regime-Modulation: Bias signal by recent USDRUB trend to capture currency-related risk premia
-    # This helps the factor remain performant across changing FX regimes
+    # 7. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
+    # This dampens the impact during low-volatility currency regimes
     usd_trend = (usdrub / usdrub.shift(252)) - 1.0
-    regime_modulated = raw_signal * (1.0 + RANK(usd_trend))
+    fx_vol = TS_STD(usdrub.pct_change(), 252) + 1e-9
+    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))
 
-    # 8. Smoothing: Shortened 30-bar decay window to increase responsiveness to market signals
-    # Balances signal churn with informational decay, targeting higher Recency RankICIR
-    smoothed_signal = DECAYLINEAR(regime_modulated, 30)
+    # 8. Smoothing: Extended 90-bar window to reduce turnover costs and improve persistence
+    # Balancing signal responsiveness with informational decay to optimize RankICIR
+    smoothed_signal = DECAYLINEAR(regime_modulated, 90)
     
     # Normalize cross-sectionally for stable ranking input
     return ZSCORE(smoothed_signal)
```

