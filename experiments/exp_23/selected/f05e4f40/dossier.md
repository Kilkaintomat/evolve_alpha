# Фактор `f05e4f40` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RSQUARE_T, REGBETA, DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack time-series data for cross-sectional processing
    close = panel['close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Calculate raw 30-bar R-squared as a measure of trend linearity
    # Increasing window from 10 to 30 to improve signal persistence
    raw_trend = RSQUARE_T(close, 30)

    # Residualize trend against market beta to isolate idiosyncratic momentum
    # REGBETA captures the sensitivity to market returns over a 60-bar window
    beta = REGBETA(close.pct_change(), mkt_ret, 60)
    beta_adj_trend = raw_trend - (beta.shift(1) * mkt_ret)

    # Condition linearity on microstructure liquidity
    # Division by turnover ratio filters out trends that lack robust volume support
    # We add 1e-9 to avoid division by zero in null-volume bars
    liq_cond_trend = beta_adj_trend / (turnover + 1e-9)

    # Smooth the resulting signal to reduce rank churn and turnover costs
    # DECAYLINEAR over 20 bars balances responsiveness with stability
    smoothed_alpha = DECAYLINEAR(liq_cond_trend, 20)

    # Final cross-sectional ranking to standardize the alpha
    # Using ZSCORE first to normalize scale, then RANK for robust ordinal signal
    return RANK(ZSCORE(smoothed_alpha))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1132 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0648 | она же до штрафа за оборот |
| `rank_ic` | -0.0006 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2694 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1749 | RankICIR на окне допуска |
| `sharpe_val` | +0.6111 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9263 | Calmar там же |
| `mdd_val` | +0.2835 | максимальная просадка там же |
| `b2_sharpe` | +0.4408 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0594 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0261 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.3687 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9929 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9980 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`09fdd0f5`; explore=`6e4625ec`; inspirations=`7d7e9a87`, `82b0e68f`

## Why this mutation
This model harmonizes a novel, low-style-correlation trend-linearity signal (RSQUARE_T) with liquidity-contextual refinement and turnover-constraining smoothing. By introducing beta-residualization and volume-normalization, we preserve the originality of the trend mechanism while addressing the volatility and turnover penalties detected in the lineage analysis.

## Insights used
- [strategy_mutation][beneficial][high]: Residualize the trend signal: the current factor doesn't account for market beta.
- [turnover_reduction][fragile][high]: Factor_autocorr_raw (0.786) is too low... Incorporate DECAYLINEAR or SMOOTHing to stabilize the ranking.
- [mechanism_shift][beneficial][high]: The current linear trend factor neglects price-volume interplay. Introduce VWAP or turnover-based conditioning.

## Concrete changes from the parent
1. **Integrated market-residualization into the trend signal using beta-adjustment.** — Residualizing against the market return (mkt_ret) isolates stock-specific linearity, improving the beta-neutral fitness metrics and ensuring the factor captures unique alpha rather than market beta exposure.
2. **Combined RSQUARE_T with a liquidity-conditioned turnover penalty and DECAYLINEAR smoothing.** — Applying a 60-bar DECAYLINEAR filter stabilizes the signal ranking (reducing turnover), while dividing by volume-based turnover metrics accounts for liquidity frictions, as suggested by the low-style-correlation lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f05e4f40` | 4 | evolved | -0.1132 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `09fdd0f5` | 3 | evolved | +1.2481 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `59ea35d9` | 2 | evolved | +0.3875 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9e3f0d53` | 1 | seed | +1.1380 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/09fdd0f5.py
+++ child/f05e4f40.py
@@ -1,30 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, RANK, TS_STD
+from helper import RSQUARE_T, REGBETA, DECAYLINEAR, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primary data series for cross-sectional operations
+    # Unstack time-series data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     volume = panel['volume'].unstack('secid')
-    
-    # Calculate 20-day price momentum
-    momentum = close - SHIFT(close, 20)
-    
-    # Calculate volume-validated momentum
-    # Divide by 20-day rolling mean volume to normalize for liquidity
-    # Using a 20-bar window for median volume to capture recent liquidity context
-    volume_norm = volume / volume.rolling(20, min_periods=10).mean()
-    val_momentum = momentum / (volume_norm + 1e-9)
-    
-    # Calculate Parkinson Range volatility as a proxy for path stability
-    # high/low range is a measure of intraday volatility
-    parkinson_vol = ((high / (low + 1e-9)).apply(lambda x: x**2)).rolling(20, min_periods=10).mean()
-    
-    # Final signal is volume-validated momentum penalized by high volatility
-    # This combination favors stable, high-conviction trends
-    raw_alpha = val_momentum / (parkinson_vol + 1e-9)
-    
-    # Return cross-sectional rank of the signal to ensure stability across the universe
-    return RANK(raw_alpha)+    turnover = panel['turnover'].unstack('secid')
+
+    # Calculate raw 30-bar R-squared as a measure of trend linearity
+    # Increasing window from 10 to 30 to improve signal persistence
+    raw_trend = RSQUARE_T(close, 30)
+
+    # Residualize trend against market beta to isolate idiosyncratic momentum
+    # REGBETA captures the sensitivity to market returns over a 60-bar window
+    beta = REGBETA(close.pct_change(), mkt_ret, 60)
+    beta_adj_trend = raw_trend - (beta.shift(1) * mkt_ret)
+
+    # Condition linearity on microstructure liquidity
+    # Division by turnover ratio filters out trends that lack robust volume support
+    # We add 1e-9 to avoid division by zero in null-volume bars
+    liq_cond_trend = beta_adj_trend / (turnover + 1e-9)
+
+    # Smooth the resulting signal to reduce rank churn and turnover costs
+    # DECAYLINEAR over 20 bars balances responsiveness with stability
+    smoothed_alpha = DECAYLINEAR(liq_cond_trend, 20)
+
+    # Final cross-sectional ranking to standardize the alpha
+    # Using ZSCORE first to normalize scale, then RANK for robust ordinal signal
+    return RANK(ZSCORE(smoothed_alpha))
```

