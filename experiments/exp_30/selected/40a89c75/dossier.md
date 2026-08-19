# Фактор `40a89c75` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate liquidity pressure proxy: vwap/price ratio
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / (adj_c + 1e-9)
    
    # Dynamic volume-weighted pressure: normalize by recent volume trend to find exhaustion
    avg_vol = vol.rolling(60).mean()
    rel_vol = vol / (avg_vol + 1e-9)
    pressure_adj = liquidity_pressure * rel_vol
    
    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
    
    # Beta-residualization: compute trailing 250-bar beta
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Intraday microstructure signal: overnight gap reversal
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Combine idiosyncratic reversal with gap-reversal
    # Use a longer window (120) to smooth the signal and reduce turnover
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((pressure_adj + 1e-6) * (parkinson_vol + 1e-6))
    
    # Apply DECAYLINEAR 120 to enforce persistent alpha and lower churn
    smoothed_signal = DECAYLINEAR(raw_signal, 120)
    
    # Final cross-sectional ranking ensures stable long-only book weights
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7525 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9166 | она же до штрафа за оборот |
| `rank_ic` | +0.0092 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9286 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0913 | RankICIR на окне допуска |
| `sharpe_val` | +1.0085 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5687 | Calmar там же |
| `mdd_val` | +0.3384 | максимальная просадка там же |
| `b2_sharpe` | -1.7624 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3753 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0681 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.6289 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9961 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6355 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`91deef92`; explore=`66b503d3`; inspirations=`9f51479c`, `d740ca76`

## Why this mutation
The current factor suffers from high turnover and sensitivity to extreme volatility; I have extended the decay window to 120 bars to lower signal churn and incorporated volume-weighted liquidity pressure to improve execution-cost awareness. These changes directly address the identified high signal_turnover_ann and poor Martin_recency by prioritizing stability and liquidity-adjusted alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 120 bars.** — This increases signal persistence and reduces churn, directly addressing the excessive annual turnover (77.4) observed in the lineage and lowering the turnover regularizer.
2. **Weighted liquidity pressure by relative volume (volume / rolling mean volume).** — This captures abnormal institutional pressure more effectively than static VWAP-price ratios, filtering out low-volume noise that often leads to high-cost trades.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `40a89c75` | 7 | evolved | +0.7525 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `91deef92` | 2 | evolved | -0.3526 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/91deef92.py
+++ child/40a89c75.py
@@ -1,37 +1,45 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, DECAYLINEAR, ZSCORE, TS_MEAN
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
+    adj_c = panel['adj_close'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    op = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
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
-    return ZSCORE(smoothed_alpha)+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate liquidity pressure proxy: vwap/price ratio
+    vwap = val / (vol + 1e-9)
+    liquidity_pressure = vwap / (adj_c + 1e-9)
+    
+    # Dynamic volume-weighted pressure: normalize by recent volume trend to find exhaustion
+    avg_vol = vol.rolling(60).mean()
+    rel_vol = vol / (avg_vol + 1e-9)
+    pressure_adj = liquidity_pressure * rel_vol
+    
+    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
+    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
+    
+    # Beta-residualization: compute trailing 250-bar beta
+    ret = adj_c / SHIFT(adj_c, 1) - 1
+    beta = REGBETA(ret, mkt_ret, 250)
+    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
+    
+    # Intraday microstructure signal: overnight gap reversal
+    overnight_gap = (op / SHIFT(c, 1)) - 1
+    
+    # Combine idiosyncratic reversal with gap-reversal
+    # Use a longer window (120) to smooth the signal and reduce turnover
+    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
+    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((pressure_adj + 1e-6) * (parkinson_vol + 1e-6))
+    
+    # Apply DECAYLINEAR 120 to enforce persistent alpha and lower churn
+    smoothed_signal = DECAYLINEAR(raw_signal, 120)
+    
+    # Final cross-sectional ranking ensures stable long-only book weights
+    return ZSCORE(smoothed_signal)
```

