# Фактор `dc461ca9` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Liquidity proxy: Amihud relative to turnover to capture microstructure
    amihud = ret.abs() / (turnover + 1e-8)
    liq_proxy = RANK(amihud)
    
    # 3. Parkinson Volatility: Measure of intraday dispersion
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 4. Regime Scaling: Dampen signals during high FX volatility to improve consistency
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Liquidity-Risk Premium
    liq_risk = resid_ret * liq_proxy * range_inv * regime_adj
    
    # 6. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 7. Smoothing to reduce turnover: Increased window to 90 to stabilize ranks
    smoothed_signal = DECAYLINEAR(norm_resid, 90)
    
    # Normalizing with ZSCORE for robust cross-sectional ordering
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7689 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8248 | она же до штрафа за оборот |
| `rank_ic` | +0.0322 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1405 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3082 | RankICIR на окне допуска |
| `sharpe_val` | +1.0812 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5547 | Calmar там же |
| `mdd_val` | +0.2312 | максимальная просадка там же |
| `b2_sharpe` | +1.3676 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2043 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1057 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.3651 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9820 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6577 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ff58441d`; explore=`f145e0c5`; inspirations=`e6e8cf89`, `c91978df`

## Why this mutation
The factor currently suffers from high signal turnover due to the 30-bar DECAYLINEAR window, hurting fitness through the turnover regularizer. By increasing this window to 90 bars and introducing a regime-dependent scaling factor using USDRUB volatility, I aim to stabilize the signal and improve drawdown consistency (Martin ratio).

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies heavily on Amihud liquidity and Parkinson range. While valid, it correlates strongly (0.896) with existing styles. Transition to cross-sectional lead-lag macro interactions to reduce style correlation.
- [threshold_tuning][fragile][medium]: The signal_turnover_ann (59.0) is too high, leading to excessive turnover costs. Increase the DECAYLINEAR window from 30 to 60-90 to stabilize rank autocorrelation and lower costs.
- [strategy_mutation][fragile][high]: Martin_recency is -1.712, indicating poor consistency across time blocks. Add a regime-switching logic using USDRUB or Brent trends to condition the momentum signal's sensitivity.

## Concrete changes from the parent
1. **Extended the signal smoothing horizon from 30 bars to 90 bars.** — This increases signal persistence and reduces daily churn, effectively lowering the turnover regularizer cost which is currently dragging down the overall fitness.
2. **Introduced a regime-dependent volatility scaling factor based on USDRUB.** — By scaling the signal strength against recent FX volatility, we dampen exposure during unstable macro regimes, which should improve the Martin recency ratio and signal consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dc461ca9` | 16 | evolved | +2.7689 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ff58441d` | 15 | evolved | +1.7655 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5cd0358a` | 8 | evolved | +1.6052 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7e87178e` | 4 | evolved | +1.2528 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `fcc75cf5` | 3 | evolved | +2.2399 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ff58441d.py
+++ child/dc461ca9.py
@@ -4,9 +4,8 @@
 from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for consistent cross-sectional processing
+    # Unstack base inputs for processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
@@ -14,38 +13,31 @@
     turnover = panel['turnover'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
-    # Using a rolling beta to adjust for market-beta exposure throughout the period
+    # 1. Idiosyncratic Momentum: Capture 60-bar residual returns
     beta = REGBETA(ret, mkt_ret, 60)
     resid_ret = ret - (beta.shift(1) * mkt_ret)
     
-    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
-    gap = np.log(open_p / close.shift(1) + 1e-6)
+    # 2. Liquidity proxy: Amihud relative to turnover to capture microstructure
+    amihud = ret.abs() / (turnover + 1e-8)
+    liq_proxy = RANK(amihud)
     
     # 3. Parkinson Volatility: Measure of intraday dispersion
-    # Higher intraday range indicates structural noise; using a 20-bar mean to stabilize the risk proxy
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
     range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
     
-    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
-    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
+    # 4. Regime Scaling: Dampen signals during high FX volatility to improve consistency
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
+
+    # 5. Liquidity-Risk Premium
+    liq_risk = resid_ret * liq_proxy * range_inv * regime_adj
     
-    # 5. Volatility adjustment for signal normalization
+    # 6. Volatility adjustment for signal normalization
     vol_adj = TS_STD(ret, 20) + 1e-9
     norm_resid = liq_risk / vol_adj
 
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
+    # 7. Smoothing to reduce turnover: Increased window to 90 to stabilize ranks
+    smoothed_signal = DECAYLINEAR(norm_resid, 90)
     
-    # Normalize cross-sectionally for stable ranking input
+    # Normalizing with ZSCORE for robust cross-sectional ordering
     return ZSCORE(smoothed_signal)
```

