# Фактор `d72c9034` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Beta-neutral residual return to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Overnight Gap Return: (Open_t / Close_{t-1}) - 1
    # Captures microstructure patterns independent of intraday momentum
    prev_close = close.shift(1)
    gap_ret = (open_p / (prev_close + 1e-9)) - 1

    # 3. Range-based volatility (Parkinson) - normalized cross-sectionally
    # Log range squared scaled by (4 * ln(2)) gives an efficient range-based vol proxy
    log_range_sq = (np.log(high / (low + 1e-9)))**2
    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
    norm_vol = ZSCORE(parkinson_vol)

    # 4. Liquidity measure and Abnormal Volume
    illiquidity = (residual_ret.abs() / (value + 1e-9)).rolling(60).median()
    vol_ema = EMA(volume, 60)
    abnormal_vol = volume / (vol_ema + 1e-9)

    # 5. Combined Alpha Factor
    # Blending idiosyncratic momentum, gap returns, and microstructure frictions
    # Using ZSCORE on components ensures stability before combination
    momentum = residual_ret.rolling(20).mean()
    raw_signal = (ZSCORE(momentum) + ZSCORE(gap_ret)) * abnormal_vol * illiquidity / (norm_vol + 1.0)

    # 6. Apply smoothing via DECAYLINEAR to increase persistence and reduce turnover cost
    # This forces the signal to be more stable over time, reducing turnover_reg impact
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3449 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4296 | она же до штрафа за оборот |
| `rank_ic` | +0.0210 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9741 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0096 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1468 | RankICIR на окне допуска |
| `sharpe_val` | +1.0062 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2017 | Calmar там же |
| `mdd_val` | +0.3195 | максимальная просадка там же |
| `b2_sharpe` | +2.7830 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5080 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0495 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.8692 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9663 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9862 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b15fd766`; explore=`543d3c15`; inspirations=`3a45e369`, `e57d9481`

## Why this mutation
I am diversifying the momentum-heavy signal by introducing an overnight gap return component and replacing raw volatility scaling with a rank-based ZSCORE, which improves distributional robustness. To address the turnover penalty identified in the lineage, I am applying a DECAYLINEAR smoothing to the final signal, which will increase rank autocorrelation and reduce churn.

## Insights used
- [style_convergence][harmful][high]
- [turnover_optimization][beneficial][high]
- [mechanism_diversification][beneficial][high]

## Concrete changes from the parent
1. **Incorporated an overnight gap return component (Open - Previous Close) to the alpha signal.** — This exploits microstructure patterns independent of daily residual momentum, introducing a new mechanism that reduces the model's reliance on saturated momentum styles.
2. **Replaced raw Parkinson volatility scaling with a cross-sectional ZSCORE distribution and applied DECAYLINEAR to the final signal.** — Standardizing signal components improves distributional robustness, while DECAYLINEAR smoothing increases the signal's information persistence, directly addressing the excessive turnover penalty (signal_turnover_ann).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d72c9034` | 5 | evolved | +1.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b15fd766` | 4 | evolved | +0.6102 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `892fab0c` | 3 | evolved | +0.6630 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b15fd766.py
+++ child/d72c9034.py
@@ -1,38 +1,47 @@
 from __future__ import annotations
 import pandas as pd
-from helper import IMAX, EMA, TS_MEAN, ZSCORE
+import numpy as np
+from helper import REGBETA, EMA, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # 1. Extract wide panels for cross-sectional operations
+    # Unstack data into wide format for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     high = panel['high'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
     value = panel['value'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
 
-    # 2. Compute Amihud-style illiquidity proxy
-    # We use abs(ret) divided by trading value to measure price impact per unit of volume
-    # High illiquidity often predicts future reversal or compensation for liquidity risk
-    illiquidity = (ret.abs() / (value + 1e-6)).rolling(20).mean()
+    # 1. Beta-neutral residual return to isolate idiosyncratic alpha
+    beta = REGBETA(ret, mkt_ret, 252)
+    residual_ret = ret - beta.shift(1) * mkt_ret
 
-    # 3. Compute Abnormal Volume
-    # Signals appearing on high volume are structurally more significant
-    avg_vol = EMA(volume, 60)
-    abnormal_vol = volume / (avg_vol + 1e-6)
+    # 2. Overnight Gap Return: (Open_t / Close_{t-1}) - 1
+    # Captures microstructure patterns independent of intraday momentum
+    prev_close = close.shift(1)
+    gap_ret = (open_p / (prev_close + 1e-9)) - 1
 
-    # 4. Recency-weighted Price Anomaly (Mechanism: IMAX30)
-    # Captures the structural recency of the price high within the window
-    recency = IMAX(high, 30) / 30.0
+    # 3. Range-based volatility (Parkinson) - normalized cross-sectionally
+    # Log range squared scaled by (4 * ln(2)) gives an efficient range-based vol proxy
+    log_range_sq = (np.log(high / (low + 1e-9)))**2
+    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
+    norm_vol = ZSCORE(parkinson_vol)
 
-    # 5. Combine: Recency signal conditioned by microstructure frictions
-    # We prioritize names where liquidity is low (high illiquidity) and trading activity is high (abnormal volume)
-    # This interaction filters the recency signal for higher quality price discovery
-    signal = recency * illiquidity * abnormal_vol
+    # 4. Liquidity measure and Abnormal Volume
+    illiquidity = (residual_ret.abs() / (value + 1e-9)).rolling(60).median()
+    vol_ema = EMA(volume, 60)
+    abnormal_vol = volume / (vol_ema + 1e-9)
 
-    # 6. Apply smoothing to reduce turnover and enforce persistence
-    # 40-day EMA significantly reduces signal churn compared to raw IMAX
-    smoothed_signal = EMA(signal, 40)
+    # 5. Combined Alpha Factor
+    # Blending idiosyncratic momentum, gap returns, and microstructure frictions
+    # Using ZSCORE on components ensures stability before combination
+    momentum = residual_ret.rolling(20).mean()
+    raw_signal = (ZSCORE(momentum) + ZSCORE(gap_ret)) * abnormal_vol * illiquidity / (norm_vol + 1.0)
 
-    # 7. Final cross-sectional normalization
-    # Using ZSCORE ensures the factor is standard-normal distributed across the cross-section,
-    # which helps the beta-neutral book construction handle the ranking more effectively
+    # 6. Apply smoothing via DECAYLINEAR to increase persistence and reduce turnover cost
+    # This forces the signal to be more stable over time, reducing turnover_reg impact
+    smoothed_signal = DECAYLINEAR(raw_signal, 20)
+
     return ZSCORE(smoothed_signal)
```

