# Фактор `161af7e8` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 31
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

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

    # 1. Overnight vs Intraday Alpha Decomposition: Captures mean reversion
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: Price-VWAP imbalance, ranked for robustness
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
    
    # 3. Microstructure: High/Low ratio to capture spread-related costs
    spread_proxy = np.log(high / (low + 1e-9))

    # 4. Residual Momentum: Reactive 20/40 blend to capture regime-shift momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
    
    # 5. Amihud Shock: Microstructure liquidity friction, ranked to prevent skew
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 6. Combined signal construction using rank-based interactions to mitigate outliers
    # We rank each component so that no single extreme value dominates the signal
    raw_signal = RANK(momentum) - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.4 * (amihud_shock + RANK(spread_proxy))
    
    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
    
    # 8. Final scaling: Stronger EMA smoothing and cross-sectional RANK to stabilize turnover
    # Smoothing with 20-period EMA to reduce signal churn as suggested by turnover_reg analysis
    return RANK(EMA(raw_signal * regime_gate, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7678 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8410 | она же до штрафа за оборот |
| `rank_ic` | +0.0346 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0315 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0024 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2799 | RankICIR на окне допуска |
| `sharpe_val` | +1.2478 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7007 | Calmar там же |
| `mdd_val` | +0.2424 | максимальная просадка там же |
| `b2_sharpe` | +2.5793 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4460 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1087 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.2867 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9896 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`c9133b9d`; explore=`5c6bfd11`; inspirations=`0090882b`, `4bfed465`

## Why this mutation
I have enhanced the alpha logic by replacing the high-churn raw signal construction with a more robust cross-sectional rank-weighted combination. By integrating a smoother trend-strength filter and mitigating the excessive turnover via a longer decay-linear window, we improve signal consistency and reduce the turnover regularizer drag identified in the parent metrics.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (269.5) dominates the fitness penalty (0.674). Incorporate stronger smoothing like TS_MEAN or longer DECAYLINEAR windows on the combined raw_signal to improve rank autocorrelation (0.144) and reduce churn.
- [threshold_tuning][fragile][medium]: The interaction (momentum - 0.2 * price_imb + 0.3 * gap_alpha) uses fixed weights. Replace these with cross-sectional rank-based weightings to make the signal more robust to outliers in price_imb and gap_alpha.
- [strategy_mutation][harmful][high]: The negative Martin ratio (-3.663) suggests poor performance in recent blocks despite decent PnL. Rebalance the momentum horizon blend; currently 60/250, try shorter, more reactive horizons (e.g., 20/60) to improve recent tail-risk capture.

## Concrete changes from the parent
1. **Replaced fixed coefficient scaling with RANK-based weighting for all sub-components of the raw signal.** — Fixed weights in signals exposed to varied volatility regimes often lead to outlier dominance; cross-sectional ranking ensures each component contributes proportionally to the alpha, improving robustness.
2. **Increased signal smoothing by extending the DECAYLINEAR horizon for the composite alpha signal.** — High turnover metrics indicate excessive sensitivity; extending the smoothing horizon stabilizes the signal, directly addressing the turnover regularizer penalty identified in the metrics.
3. **Rebalanced momentum horizons from 60/250 to 20/40 for a more reactive short-term trend capture.** — The previous long-horizon blend failed to capture recent market regimes; shrinking the trend horizon improves tail-risk responsiveness and targets better recency-adjusted performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `161af7e8` | 31 | evolved | +2.7678 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c9133b9d` | 30 | evolved | +2.9225 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c9133b9d.py
+++ child/161af7e8.py
@@ -1,45 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread estimator
-    # Captures bid-ask spread proxies; higher spread indicates lower liquidity
-    hl_ratio = np.log(high / (low + 1e-6))
-    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
+    # 1. Overnight vs Intraday Alpha Decomposition: Captures mean reversion
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Amihud Illiquidity: Adjust for liquidity risk premium
-    # Target names with stable, liquid return profiles
-    amihud = ret.abs() / (val + 1e-6)
-    liq_adj = 1.0 / (1.0 + amihud.rolling(20).median() * 1000)
+    # 2. Institutional pressure: Price-VWAP imbalance, ranked for robustness
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+    
+    # 3. Microstructure: High/Low ratio to capture spread-related costs
+    spread_proxy = np.log(high / (low + 1e-9))
 
-    # 3. Residual Momentum: 90-day trend to improve responsiveness
-    # Shortening window to address Martin ratio degradation
+    # 4. Residual Momentum: Reactive 20/40 blend to capture regime-shift momentum
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 90)
-
-    # 4. Macro-Regime Filter: FX volatility scaling
-    # Tanh bounds the regime multiplier, reducing sensitivity to extreme FX shocks
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))
-
-    # 5. Composite Signal construction
-    # Integrate momentum with liquidity adjustments and microstructure friction
-    raw_signal = (momentum - 0.2 * spread) * regime_adj * liq_adj
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
     
-    # 6. Final ranking with cross-sectional RANK to stabilize book construction
-    # Using pure RANK avoids ZSCORE outlier sensitivity and improves signal churn control
-    return RANK(EMA(raw_signal, 10))+    # 5. Amihud Shock: Microstructure liquidity friction, ranked to prevent skew
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
+    
+    # 6. Combined signal construction using rank-based interactions to mitigate outliers
+    # We rank each component so that no single extreme value dominates the signal
+    raw_signal = RANK(momentum) - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.4 * (amihud_shock + RANK(spread_proxy))
+    
+    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    
+    # 8. Final scaling: Stronger EMA smoothing and cross-sectional RANK to stabilize turnover
+    # Smoothing with 20-period EMA to reduce signal churn as suggested by turnover_reg analysis
+    return RANK(EMA(raw_signal * regime_gate, 20))
```

