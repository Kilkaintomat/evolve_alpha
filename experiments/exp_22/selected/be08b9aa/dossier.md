# Фактор `be08b9aa` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Intraday pressure (Close vs VWAP)
    # Captures liquidity-driven deviations; inverse sign exploits mean reversion
    pressure = -(c - vwap) / (c + 1e-6)

    # 2. Risk-adjusted Momentum: 20-day mean trend scaled by Parkinson Volatility
    # Parkinson Range provides a robust proxy for intraday volatility
    parkinson_vol = np.log(h / l).rolling(20).std()
    trend = ret.rolling(20).mean() / (parkinson_vol + 1e-6)

    # 3. Market neutralization: isolate idiosyncratic alpha
    # Subtract beta-residual to ensure market independence
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    residual_alpha = trend - (beta * mkt_ret)

    # 4. Composite signal creation
    # Combine pressure and residual trend to diversify strategy alpha
    raw_signal = RANK(residual_alpha) + RANK(pressure)

    # 5. Decay and Smoothing: 5-day window to reduce turnover and increase responsiveness
    # Faster decay window (5 days) addresses the high autocorrelation observed (0.989)
    final_factor = DECAYLINEAR(raw_signal, 5)

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2789 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4758 | она же до штрафа за оборот |
| `rank_ic` | +0.0248 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3768 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2061 | RankICIR на окне допуска |
| `sharpe_val` | +0.9185 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1473 | Calmar там же |
| `mdd_val` | +0.3116 | максимальная просадка там же |
| `b2_sharpe` | +2.6315 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4307 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0516 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +78.7543 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9298 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9947 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`412d13d1`; explore=`66798ee6`; inspirations=`3e2c0f94`, `9e17db4e`

## Why this mutation
The existing factor suffers from excessive persistence (autocorrelation 0.989) and style crowding. This mutation introduces an independent liquidity-adjusted intraday pressure signal (VWAP deviation) and a volatility-scaled momentum component to break the current style-crowding while increasing responsiveness.

## Insights used
- strategy_mutation [beneficial] [high]: High factor_autocorr_raw (0.989) indicates excessive persistence.
- style_diversification [harmful] [high]: Style_max_corr (0.894) is high, suggesting the factor is a momentum-liquidity hybrid clone.
- new_mechanism [beneficial] [high]: Integrate volume-weighted average price (VWAP) deviation from close as a proxy for intraday pressure.

## Concrete changes from the parent
1. **Integrated an intraday pressure signal based on the deviation of close price from VWAP.** — Adding a microstructure-based pressure signal helps diversify away from pure price-momentum trends, reducing the style-max correlation and capturing transient liquidity-driven alpha.
2. **Replaced the high-autocorrelation EWM smoothing with a more responsive 5-day decay window.** — Shortening the decay window forces the factor to discard stale information faster, reducing autocorrelation and improving the responsiveness to short-term market regime shifts.
3. **Added risk-parity scaling using an inverse 20-day Parkinson Volatility denominator.** — By scaling signals by the inverse of their realized volatility, we prioritize stable trends and reduce exposure to high-volatility lottery stocks which are prone to drawdown.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `be08b9aa` | 8 | evolved | +2.2789 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `412d13d1` | 7 | evolved | +2.3360 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/412d13d1.py
+++ child/be08b9aa.py
@@ -1,40 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, TS_STD, EMA, ZSCORE
+from helper import RANK, REGBETA, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel series for cross-sectional operations
+    # Unstack dataframes for cross-sectional operations
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
-    
-    # 1. Structural Trend: 120-day high-recency score to capture momentum
-    # Preserved IMAX from parent for its structural growth signal
-    trend_signal = RANK(IMAX(h, 120) / 120.0)
-    
-    # 2. Microstructure: Close/VWAP deviation identifies price-volume divergence
-    # Replaced volatile 5-day reversal with this smoother microstructure proxy
-    pressure = RANK(c / vwap.replace(0.0, np.nan))
-    
-    # 3. Macro-Conditioning: Brent trend captures macro sensitivity
-    # Provides exposure adjustment to oil-price regimes for MOEX-listed names
-    brent_trend = EMA(brent.pct_change(), 20)
-    macro_tilt = 1.0 + brent_trend
-    
-    # 4. Volatility Scaling: Use 120-day STD as risk denominator
-    # Rank-standardized to improve cross-sectional dispersion
-    vol = RANK(TS_STD(ret, 120))
-    
-    # 5. Composite Alpha construction
-    # Combining trend and microstructure, modulated by macro regime
-    # Using ZSCORE internally to keep components comparable
-    raw_signal = (trend_signal - pressure) * macro_tilt
-    
-    # Final ranking with volatility normalization penalty
-    # Dividing by vol ensures higher-risk names are penalized, improving Sharpe
-    final_factor = RANK(raw_signal) / (0.5 + vol)
-    
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: Intraday pressure (Close vs VWAP)
+    # Captures liquidity-driven deviations; inverse sign exploits mean reversion
+    pressure = -(c - vwap) / (c + 1e-6)
+
+    # 2. Risk-adjusted Momentum: 20-day mean trend scaled by Parkinson Volatility
+    # Parkinson Range provides a robust proxy for intraday volatility
+    parkinson_vol = np.log(h / l).rolling(20).std()
+    trend = ret.rolling(20).mean() / (parkinson_vol + 1e-6)
+
+    # 3. Market neutralization: isolate idiosyncratic alpha
+    # Subtract beta-residual to ensure market independence
+    beta = REGBETA(ret, mkt_ret, 250).shift(1)
+    residual_alpha = trend - (beta * mkt_ret)
+
+    # 4. Composite signal creation
+    # Combine pressure and residual trend to diversify strategy alpha
+    raw_signal = RANK(residual_alpha) + RANK(pressure)
+
+    # 5. Decay and Smoothing: 5-day window to reduce turnover and increase responsiveness
+    # Faster decay window (5 days) addresses the high autocorrelation observed (0.989)
+    final_factor = DECAYLINEAR(raw_signal, 5)
+
     return final_factor
```

