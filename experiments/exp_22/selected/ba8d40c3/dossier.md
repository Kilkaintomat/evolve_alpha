# Фактор `ba8d40c3` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 47
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Endogenous Microstructure: VWAP-to-Price ratio captures price pressure
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0
    pressure_signal = RANK(EMA(vwap_pressure, 10))

    # 2. Adaptive Multi-scale Residual Trend: Decay-weighted beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Use trend persistence with DECAYLINEAR for better signal memory
    trend_signal = RANK(DECAYLINEAR(res_ret, 40))

    # 3. Microstructure Gap Factor: Normalized cross-sectionally to stabilize influence
    overnight = (o / c_prev - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = ZSCORE(overnight - intraday)

    # 4. Liquidity: Rank-based Amihud shock to reduce sensitivity to outliers
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = RANK(amihud - TS_MEAN(amihud, 126))

    # 5. Volatility Regime Scaling: Market vol dampener for risk-adjusted ranking
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / TS_MEAN(mkt_vol, 252))

    # 6. Composite signal: Balanced blending of trend, microstructure, and liquidity
    raw_signal = (0.4 * trend_signal + 0.3 * gap_anomaly + 0.3 * pressure_signal - 0.2 * liq_shock) * regime_dampener

    # 7. Final rank with 20-bar DECAYLINEAR smoothing to balance responsiveness and turnover
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0012 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1095 | она же до штрафа за оборот |
| `rank_ic` | +0.0311 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9544 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1354 | RankICIR на окне допуска |
| `sharpe_val` | +0.5200 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7450 | Calmar там же |
| `mdd_val` | +0.3352 | максимальная просадка там же |
| `b2_sharpe` | +1.4607 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2485 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0789 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.3280 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9736 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9912 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5fde417f`; explore=`b9bf96a1`; inspirations=`407b1085`, `98d0ab08`

## Why this mutation
The model preserves proven residual-momentum and gap-anomaly components while replacing brittle macro-regime filters with a robust VWAP-to-Price ratio to capture microstructure pressure. By incorporating a decay-weighted beta and cross-sectional ranking of Amihud liquidity, the factor improves signal-to-noise ratio and reduces turnover dependency.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][medium]
- [strategy_mutation][beneficial][low]

## Concrete changes from the parent
1. **Replaced external macro regime filters (USDRUB) with an endogenous microstructure pressure measure (VWAP-to-Price ratio).** — Endogenous signals like price-vs-VWAP are less style-correlated than exogenous macro variables, reducing style_max_corr while capturing intraday liquidity exhaustion or accumulation pressure.
2. **Upgraded static beta to DECAYLINEAR-weighted residual returns.** — Using a decay-weighted trend measure instead of simple EMA residuals allows the factor to adapt faster to sudden changes in market regimes while maintaining structural stability.
3. **Converted Amihud shock from Z-score to cross-sectional RANK.** — Z-score normalization is sensitive to outlier spikes in liquidity; Rank-based cross-sectional normalization ensures the factor remains distributionally robust across different market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ba8d40c3` | 47 | evolved | +3.0012 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5fde417f` | 46 | evolved | +2.5561 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `70c1dbc6` | 41 | evolved | +2.0263 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a73163fe` | 28 | evolved | +2.7711 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1ba78fc2` | 27 | evolved | +1.3654 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `93776dad` | 22 | evolved | +2.2173 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `70c33364` | 21 | evolved | +1.8328 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5fde417f.py
+++ child/ba8d40c3.py
@@ -1,44 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market primitives for cross-sectional operations
+    # Unstack core market primitives for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c_prev = c.shift(1)
     v = panel['value'].unstack('secid').replace(0, 1e-6)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Macro-Regime: USDRUB trend as a proxy for systemic risk
-    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
-    macro_regime = np.tanh(usd_delta * 10.0)
+    # 1. Endogenous Microstructure: VWAP-to-Price ratio captures price pressure
+    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0
+    pressure_signal = RANK(EMA(vwap_pressure, 10))
 
-    # 2. Beta-Residual Trend: Longer 60d window to prioritize persistence
+    # 2. Adaptive Multi-scale Residual Trend: Decay-weighted beta-neutral returns
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = ZSCORE(EMA(res_ret, 60))
+    # Use trend persistence with DECAYLINEAR for better signal memory
+    trend_signal = RANK(DECAYLINEAR(res_ret, 40))
 
-    # 3. Microstructure Gap Factor: Normalized cross-sectionally to ensure stable distribution
+    # 3. Microstructure Gap Factor: Normalized cross-sectionally to stabilize influence
     overnight = (o / c_prev - 1.0)
     intraday = (c / o - 1.0)
     gap_anomaly = ZSCORE(overnight - intraday)
 
-    # 4. Liquidity: Amihud liquidity shock, normalized
+    # 4. Liquidity: Rank-based Amihud shock to reduce sensitivity to outliers
     amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
-    liq_shock = ZSCORE(amihud - TS_MEAN(amihud, 60))
+    liq_shock = RANK(amihud - TS_MEAN(amihud, 126))
 
-    # 5. Volatility Regime Scaling: Applied selectively to the trend component
-    # This prevents trend signals from dominating during high-volatility market crashes
+    # 5. Volatility Regime Scaling: Market vol dampener for risk-adjusted ranking
     mkt_vol = TS_STD(mkt_ret, 20)
-    vol_dampener = 1.0 / (1.0 + (mkt_vol / TS_MEAN(mkt_vol, 252)))
+    regime_dampener = 1.0 / (1.0 + mkt_vol / TS_MEAN(mkt_vol, 252))
 
     # 6. Composite signal: Balanced blending of trend, microstructure, and liquidity
-    # Higher weight on gap_anomaly helps capture mean-reversion during high-volatility
-    raw_signal = (0.4 * trend_signal * vol_dampener) + (0.4 * gap_anomaly) - (0.2 * liq_shock)
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_anomaly + 0.3 * pressure_signal - 0.2 * liq_shock) * regime_dampener
 
-    # 7. Adaptive Smoothing: 20-bar decay to balance signal responsiveness and turnover regularizer
+    # 7. Final rank with 20-bar DECAYLINEAR smoothing to balance responsiveness and turnover
     return RANK(DECAYLINEAR(raw_signal, 20))
```

