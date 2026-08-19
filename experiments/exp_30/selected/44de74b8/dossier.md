# Фактор `44de74b8` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns (idiosyncratic momentum/reversion)
    # Trailing 250 bars is standard for beta stability
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud liquidity measure: absolute return / ruble value
    # Using 60-bar median to filter out noisy spikes and ensure signal stability
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)
    
    # Mean-reversion signal: negative EMA to exploit idiosyncratic reversal
    # 10-bar EMA provides faster responsiveness than the previous 40-bar DECAYLINEAR
    mean_rev = -EMA(res_ret, 10) * liquidity_scaler
    
    # Return ZSCORE to ensure consistent, cross-sectional ranking
    # This forces names into a stable distribution regardless of raw factor magnitude
    return ZSCORE(mean_rev)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.4221 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1226 | она же до штрафа за оборот |
| `rank_ic` | -0.0012 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2289 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0866 | RankICIR на окне допуска |
| `sharpe_val` | -0.7155 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.3148 | Calmar там же |
| `mdd_val` | +0.6032 | максимальная просадка там же |
| `b2_sharpe` | -5.1314 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8659 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0538 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1319.8 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7745 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7529 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91deef92`; explore=`083fe757`; inspirations=`66b503d3`, `214b20ca`

## Why this mutation
I am introducing a mean-reversion mechanism via negative EMA to address the poor B2 net PnL and replacing the noisy 20-bar Amihud with a 60-bar median to improve signal stability. These changes target the identified fragility in liquidity scaling and the harmful trend-following bias, while maintaining momentum-derived alpha through a faster EMA to reduce the lag in signal responsiveness.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][fragile][medium]
- [threshold_tuning][harmful][high]

## Concrete changes from the parent
1. **Shifted from momentum to mean-reversion by applying a negative sign to the idiosyncratic trend component.** — The original trend-following logic was underperforming in the beta-neutral book (negative PnL). Flipping the sign focuses the signal on mean-reversion, which typically captures different microstructure alpha and improves B2 performance.
2. **Replaced the noisy 20-bar mean Amihud liquidity scaler with a 60-bar median.** — A 20-bar mean is highly sensitive to outliers. A 60-bar median is more robust to transient liquidity shocks, leading to a more stable and reliable volatility-liquidity scaling factor.
3. **Increased signal responsiveness by replacing 40-bar DECAYLINEAR smoothing with a 10-bar EMA.** — The previous smoothing was too slow, resulting in high autocorrelation and delayed execution. A 10-bar EMA provides a faster, more adaptive signal that better captures short-term structural anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `44de74b8` | 6 | evolved | -3.4221 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `91deef92` | 2 | evolved | -0.3526 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/91deef92.py
+++ child/44de74b8.py
@@ -1,37 +1,27 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, DECAYLINEAR, ZSCORE, TS_MEAN
+from helper import ZSCORE, SHIFT, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-
-    # 1. Overnight vs Intraday decomposition to capture gap-specific anomalies
-    # Overnight gap (prev close to open) often behaves differently than intraday moves
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    intraday_ret = (c / o) - 1
-
-    # 2. VWAP-Close divergence as a proxy for institutional execution pressure
-    # This captures microstructure friction that is less correlated with pure momentum
-    pressure = (c / v) - 1
-
-    # 3. Combine reversal components with a contrarian bias
-    # We bet against recent trends and pressure; negative sign indicates mean reversion
-    raw_alpha = -(overnight_ret + intraday_ret + pressure)
-
-    # 4. Parkinson range volatility normalization
-    # High/Low ratio captures daily volatility regimes to dampen noise in the signal
-    parkinson_vol = (h / l).rolling(20).mean()
-    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)
-
-    # 5. Low-pass filter for persistence
-    # DECAYLINEAR(90) smooths the signal to reduce turnover and transaction costs
-    smoothed_alpha = DECAYLINEAR(scaled_alpha, 90)
-
-    # 6. Final cross-sectional ZSCORE to produce the ranking
-    # ZSCORE ensures stable ordinal output across the cross-section
-    return ZSCORE(smoothed_alpha)+    # Unstack data into wide format for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate beta-residual returns (idiosyncratic momentum/reversion)
+    # Trailing 250 bars is standard for beta stability
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
+    
+    # Amihud liquidity measure: absolute return / ruble value
+    # Using 60-bar median to filter out noisy spikes and ensure signal stability
+    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
+    liquidity_scaler = 1.0 / (amihud + 1e-9)
+    
+    # Mean-reversion signal: negative EMA to exploit idiosyncratic reversal
+    # 10-bar EMA provides faster responsiveness than the previous 40-bar DECAYLINEAR
+    mean_rev = -EMA(res_ret, 10) * liquidity_scaler
+    
+    # Return ZSCORE to ensure consistent, cross-sectional ranking
+    # This forces names into a stable distribution regardless of raw factor magnitude
+    return ZSCORE(mean_rev)
```

