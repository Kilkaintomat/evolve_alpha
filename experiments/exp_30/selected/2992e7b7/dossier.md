# Фактор `2992e7b7` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for efficient cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].groupby(level='begin').first()

    # Adaptive Parkinson volatility using 10-bar EMA to better capture microstructure regime shifts
    parkinson = EMA((h / (l + 1e-9)), 10)
    
    # Microstructure divergence (VWAP vs Close) with SIGNEDPOWER to dampen outlier dominance
    # This non-linear mapping makes the signal more robust to noisy outliers
    divergence = (vw / (c + 1e-9)) - 1.0
    raw_signal = SIGNEDPOWER(divergence, 0.5) / (parkinson + 1e-6)

    # Macro-Conditioning: FX trend interaction using a faster 30-bar trend signal
    # Captures systemic liquidity shifts relevant to MOEX
    fx_trend = usdrub.rolling(30).mean().pct_change(10).reindex(c.index, axis=0)
    macro_signal = raw_signal.mul(fx_trend, axis=0)

    # Market Neutralization: Residualize against market beta using 120-bar window
    # Shorter window ensures better local market neutrality in shifting regimes
    beta = REGBETA(ret, mkt, 120)
    residual = macro_signal - (beta.shift(1) * mkt)

    # Temporal Smoothing: Reduced window to 30 bars to increase signal recency
    # and improve responsiveness to market microstructure regime changes
    final_signal = DECAYLINEAR(residual, 30)

    return final_signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9113 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4766 | она же до штрафа за оборот |
| `rank_ic` | +0.0048 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1181 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0442 | RankICIR на окне допуска |
| `sharpe_val` | +0.5061 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2664 | Calmar там же |
| `mdd_val` | +0.3587 | максимальная просадка там же |
| `b2_sharpe` | -2.4444 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4962 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0137 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +555.1724 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9258 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8203 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`84457208`; explore=`93006e8d`; inspirations=`b9e1567e`, `f5f70a89`

## Why this mutation
I am introducing a non-linear VWAP-to-Close deviation factor to dampen outliers and a faster decay process to address the signal turnover penalty. These changes specifically target the identified need for microstructure-informed signal stability and regime sensitivity.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (352.1) relative to its slow autocorrelation (0.939).
- [strategy_mutation][beneficial][high]: VWAP/Close divergence is a strong microstructure indicator but is currently linear. Introduce a non-linear transform (e.g., SIGNEDPOWER or rank-based mapping) to dampen outliers and improve cross-sectional stability.
- [threshold_tuning][fragile][medium]: Parkinson volatility normalization (H/L) is currently a 20-bar mean. This is static; consider using a shorter lookback or a decay-weighted volatility estimate to better capture rapid microstructure regime shifts.

## Concrete changes from the parent
1. **Implemented a SIGNEDPOWER transformation on the VWAP-Close divergence signal.** — Non-linear transformation dampens the impact of extreme price-VWAP outliers which are often transient noise rather than persistent alpha, leading to improved cross-sectional stability.
2. **Replaced static 20-bar Parkinson volatility with a 10-bar EMA.** — A shorter, exponentially-weighted lookback captures rapid shifts in microstructure volatility, allowing the signal normalization to adapt more quickly to changing market conditions.
3. **Reduced the DECAYLINEAR smoothing window to 30 bars.** — Shortening the smoothing window improves signal responsiveness to regime shifts and helps balance the turnover vs. persistence trade-off indicated by the current high signal turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2992e7b7` | 8 | evolved | -0.9113 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `84457208` | 7 | evolved | +0.1062 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `66b503d3` | 6 | evolved | +0.8179 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f4527a45` | 1 | seed | -0.7651 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/84457208.py
+++ child/2992e7b7.py
@@ -1,45 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, CORR
+from helper import DECAYLINEAR, REGBETA, EMA, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide panels for cross-sectional operations
-    adj_c = panel['adj_close'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    hi = panel['high'].unstack('secid')
-    op = panel['open'].unstack('secid')
+    # Unstack data into wide format for efficient cross-sectional operations
     c = panel['close'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].groupby(level='begin').first()
+
+    # Adaptive Parkinson volatility using 10-bar EMA to better capture microstructure regime shifts
+    parkinson = EMA((h / (l + 1e-9)), 10)
     
-    # Calculate liquidity pressure (VWAP vs price)
-    vwap = val / (vol + 1e-9)
-    liquidity_pressure = vwap / (adj_c + 1e-9)
-    
-    # Parkinson volatility (20-bar) for dynamic noise scaling
-    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
-    
-    # Compute trailing 250-bar beta for residual returns
-    ret = adj_c / SHIFT(adj_c, 1) - 1
-    beta = REGBETA(ret, mkt_ret, 250)
-    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
-    
-    # Microstructure signal: overnight gap reversal
-    overnight_gap = (op / SHIFT(c, 1)) - 1
-    
-    # Lead-lag term: correlation between stock residual returns and market returns
-    # Captures cross-sectional lead-lag effects to enhance residual predictability
-    lead_lag = CORR(beta_neutral_ret, mkt_ret, 60)
-    
-    # Combine idiosyncratic reversal, gap-reversal, and lead-lag indicator
-    # Signals are scaled by liquidity and volatility
-    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
-    raw_signal = (idiosyncratic_reversal - overnight_gap + lead_lag) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
-    
-    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
-    # Window increased to 200 to significantly lower turnover
-    smoothed_signal = DECAYLINEAR(raw_signal, 200)
-    
-    # Return ZSCORE for robust cross-sectional ranking
-    return ZSCORE(smoothed_signal)+    # Microstructure divergence (VWAP vs Close) with SIGNEDPOWER to dampen outlier dominance
+    # This non-linear mapping makes the signal more robust to noisy outliers
+    divergence = (vw / (c + 1e-9)) - 1.0
+    raw_signal = SIGNEDPOWER(divergence, 0.5) / (parkinson + 1e-6)
+
+    # Macro-Conditioning: FX trend interaction using a faster 30-bar trend signal
+    # Captures systemic liquidity shifts relevant to MOEX
+    fx_trend = usdrub.rolling(30).mean().pct_change(10).reindex(c.index, axis=0)
+    macro_signal = raw_signal.mul(fx_trend, axis=0)
+
+    # Market Neutralization: Residualize against market beta using 120-bar window
+    # Shorter window ensures better local market neutrality in shifting regimes
+    beta = REGBETA(ret, mkt, 120)
+    residual = macro_signal - (beta.shift(1) * mkt)
+
+    # Temporal Smoothing: Reduced window to 30 bars to increase signal recency
+    # and improve responsiveness to market microstructure regime changes
+    final_signal = DECAYLINEAR(residual, 30)
+
+    return final_signal
```

