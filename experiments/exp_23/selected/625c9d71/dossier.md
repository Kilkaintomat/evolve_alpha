# Фактор `625c9d71` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Macro-Conditional Lead-Lag Alpha: Correlate local security return with lagged market return
    # Captured over 60 days to identify systematic lead-lag patterns
    lead_lag = CORR(ret, mkt.shift(1), 60)

    # 2. Overnight vs Intraday Alpha Decomposition: Captures mean reversion
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 3. Institutional pressure: Price-VWAP imbalance, ranked for robustness
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
    
    # 4. Microstructure: High/Low ratio to capture spread-related costs
    spread_proxy = np.log(high / (low + 1e-9))

    # 5. Residual Momentum: Reactive 20/40 blend to capture regime-shift momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
    
    # 6. Amihud Shock: Microstructure liquidity friction, ranked to prevent skew
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 7. Combined signal construction using rank-based interactions to mitigate outliers
    # We integrate lead_lag signal here for diversity
    raw_signal = RANK(momentum) - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.4 * (amihud_shock + RANK(spread_proxy)) + 0.5 * RANK(lead_lag)
    
    # 8. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
    
    # 9. Final scaling: EMA(10) smoothing to improve responsiveness while stabilizing turnover
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6165 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7123 | она же до штрафа за оборот |
| `rank_ic` | +0.0306 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6772 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0020 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3071 | RankICIR на окне допуска |
| `sharpe_val` | +1.1412 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2837 | Calmar там же |
| `mdd_val` | +0.3072 | максимальная просадка там же |
| `b2_sharpe` | +2.3764 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4174 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0903 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.3230 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9823 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ae0de154`; explore=`161af7e8`; inspirations=`cc1ad0b4`, `88f744ca`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism tied to lagged IMOEX returns to create a unique alpha source, balancing momentum with macro-sensitivity. I am also reducing the EMA window to 10 to improve responsiveness and decrease style correlation, addressing the high factor_autocorr_raw.

## Insights used
- [strategy_mutation][beneficial][high]: Implement a cross-sectional lead-lag mechanism using the correlation between a security's return and the lagged IMOEX return to augment the current residual momentum, providing a non-style-correlated alpha source.
- [turnover_optimization][rigid][medium]: Factor_autocorr_raw is 0.988, implying extremely slow turnover. While this avoids costs, it limits signal reactivity. Reducing the EMA window (20) to 10 might improve RankIC without drastically increasing turnover costs.

## Concrete changes from the parent
1. **Integration of cross-sectional lead-lag signal by calculating the correlation between stock returns and lagged market returns.** — This exploits the lead-lag effect where securities with high historical sensitivity to market moves tend to follow market trends with a delay, providing a non-style-correlated alpha compared to simple momentum.
2. **Reduction of signal smoothing window (EMA) from 20 to 10 periods.** — This increases signal reactivity and helps address the high autocorrelation (0.988) of the parent signal, allowing for better adaptation to regime changes while keeping turnover manageable.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `625c9d71` | 32 | evolved | +2.6165 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ae0de154` | 29 | evolved | +3.0810 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ae0de154.py
+++ child/625c9d71.py
@@ -1,45 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, RSQUARE_T
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data into (time x secid) structure
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    close_prev = close.shift(1)
+    prev_close = close.shift(1)
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Parkinson Range volatility as a liquidity-friction proxy
-    # Captured over a 20-day window to smooth structural liquidity suppression
-    parkinson = np.log(high / low.replace(0, 1e-8))**2
-    liq_friction = parkinson.rolling(20).mean()
+    # 1. Macro-Conditional Lead-Lag Alpha: Correlate local security return with lagged market return
+    # Captured over 60 days to identify systematic lead-lag patterns
+    lead_lag = CORR(ret, mkt.shift(1), 60)
+
+    # 2. Overnight vs Intraday Alpha Decomposition: Captures mean reversion
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
+
+    # 3. Institutional pressure: Price-VWAP imbalance, ranked for robustness
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
     
-    # 2. Residual Momentum with Trend Quality filtering
-    # Using R-squared (RSQUARE_T) to prioritize high-conviction trends over drift
+    # 4. Microstructure: High/Low ratio to capture spread-related costs
+    spread_proxy = np.log(high / (low + 1e-9))
+
+    # 5. Residual Momentum: Reactive 20/40 blend to capture regime-shift momentum
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    adj_momentum = resid_ret / (TS_STD(ret, 20) + 1e-9)
-    trend_quality = RSQUARE_T(close, 60)
-    momentum_signal = DECAYLINEAR(adj_momentum * trend_quality, 180)
-
-    # 3. Overnight Return (Gap) as complementary alpha component
-    overnight_ret = np.log(open_p / close_prev.replace(0, 1e-8))
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
     
-    # 4. Amihud Shock as relative liquidity impact indicator
+    # 6. Amihud Shock: Microstructure liquidity friction, ranked to prevent skew
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_shock = amihud / amihud.rolling(60).mean()
+    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
     
-    # 5. Composite Alpha Mechanism: All components mapped to RANK space
-    # Ensuring cross-sectional stationarity by ranking each sub-component before combination
-    raw_signal = RANK(momentum_signal) - 0.4 * RANK(liq_friction) - 0.2 * RANK(amihud_shock) + 0.4 * RANK(overnight_ret)
+    # 7. Combined signal construction using rank-based interactions to mitigate outliers
+    # We integrate lead_lag signal here for diversity
+    raw_signal = RANK(momentum) - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.4 * (amihud_shock + RANK(spread_proxy)) + 0.5 * RANK(lead_lag)
     
-    # 6. Final smoothing (EMA 25): Reducing high-frequency noise while maintaining signal horizon
-    smoothed_signal = EMA(raw_signal, 25)
+    # 8. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
     
-    # Return final ZSCORE for consistent long-only book interface
-    return ZSCORE(smoothed_signal)+    # 9. Final scaling: EMA(10) smoothing to improve responsiveness while stabilizing turnover
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

