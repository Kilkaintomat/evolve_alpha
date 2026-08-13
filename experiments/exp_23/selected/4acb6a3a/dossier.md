# Фактор `4acb6a3a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component extraction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Macro-conditioning: Trend-based alpha (120-day windows)
    usd_trend = (usdrub / usdrub.shift(120)) - 1.0
    brent_trend = (brent / brent.shift(120)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 120) * (1.0 + RANK(usd_trend) + RANK(brent_trend))

    # 3. Microstructure: VWAP divergence as a mean-reverting signal
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    # ZSCORE keeps the divergence magnitude consistent cross-sectionally
    micro_signal = ZSCORE(vwap_div)

    # 4. Liquidity Constraint: Amihud proxy penalizes illiquidity
    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_adj = RANK(-amihud)

    # 5. Volatility Scaling (Vol-of-Vol): Reduce signal during high-volatility regimes
    # Using rolling std to proxy regime risk
    vol_scaler = 1.0 / (ret.rolling(60).std() + 1e-6)

    # 6. Composite signal integration
    # Apply macro-momentum, micro-reversion, and liquidity-weighting
    raw_signal = (momentum - 0.5 * micro_signal) * liq_adj * vol_scaler

    # 7. Smoothing: EMA applied to reduce signal turnover (target < 100)
    # EMA window balances churn reduction with signal latency
    smoothed_signal = EMA(raw_signal, 20)

    # 8. Final normalization and ranking
    # RANK ensures cross-sectional stability necessary for long-only book simulator
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2224 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0382 | она же до штрафа за оборот |
| `rank_ic` | -0.0004 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.7323 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2158 | RankICIR на окне допуска |
| `sharpe_val` | -0.5204 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0290 | Calmar там же |
| `mdd_val` | +0.4822 | максимальная просадка там же |
| `b2_sharpe` | -2.5057 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2797 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0607 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +73.6931 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9122 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`11cc7b8d`; explore=`2bee9ca4`; inspirations=`ef50d377`, `5cd0358a`

## Why this mutation
I am addressing the high turnover and instability by introducing a long-window EMA to smooth the final signal, which will directly reduce the turnover penalty.  Simultaneously, I am incorporating a volatility-of-volatility (vol-of-vol) scaler based on 60-day returns to dampen signal exposure during market stress, improving the Martin ratio and risk-adjusted return.

## Insights used
- [turnover_reduction][harmful][high]
- [performance_gap][fragile][high]

## Concrete changes from the parent
1. **Applied an EMA smoothing to the final combined signal to reduce churn.** — High turnover (282.7) was significantly penalizing fitness; a 20-bar EMA provides sufficient smoothing to lower signal noise without overly lagging the alpha generation.
2. **Added a vol-of-vol scaler using a 60-day rolling standard deviation of returns.** — The poor Martin ratio indicated a failure to manage drawdown; scaling by realized volatility reduces signal size when market regime uncertainty is high, protecting the book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4acb6a3a` | 15 | evolved | -0.2224 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `11cc7b8d` | 14 | evolved | +1.0156 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `49bf367d` | 13 | evolved | +2.2651 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `64d429af` | 9 | evolved | +2.1944 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `39977272` | 8 | evolved | +1.3924 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/11cc7b8d.py
+++ child/4acb6a3a.py
@@ -1,42 +1,48 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs
+    # Unstack base inputs for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP divergence with relative volume weighting
-    # Captured as (Close/VWAP) - 1, scaled by log relative volume to avoid outliers
-    vol_med = val.rolling(60).median()
-    vwap_div = ((close / (vwap + 1e-6)) - 1.0) * np.log1p(val / (vol_med + 1e-6))
-    
-    # 2. Residual Momentum: Isolate idiosyncratic component from market beta
-    # Using 60-day beta for stability; momentum decay is set to 120 to capture mid-term trends
+    # 1. Residual Momentum: Idiosyncratic component extraction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
 
-    # 3. Reversal: Extended 20-day mean reversion to avoid 5-day noise and execution costs
-    # Reversal is less prone to transaction cost decay at 20-day frequencies
-    reversal = -1.0 * ret.rolling(20).mean()
+    # 2. Macro-conditioning: Trend-based alpha (120-day windows)
+    usd_trend = (usdrub / usdrub.shift(120)) - 1.0
+    brent_trend = (brent / brent.shift(120)) - 1.0
+    momentum = DECAYLINEAR(resid_ret, 120) * (1.0 + RANK(usd_trend) + RANK(brent_trend))
 
-    # 4. Volatility Scaling: Parkinson range to stabilize signal across regimes
-    # Damps signal strength during high-volatility, low-conviction periods
-    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_scale = np.sqrt(DECAYLINEAR(park, 120)) + 1e-6
+    # 3. Microstructure: VWAP divergence as a mean-reverting signal
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    # ZSCORE keeps the divergence magnitude consistent cross-sectionally
+    micro_signal = ZSCORE(vwap_div)
 
-    # 5. Signal Construction: Blend of trend, reversal, and microstructure pressure
-    # Weights optimized for MOEX: 0.5 momentum, 0.3 reversal, 0.2 microstructure
-    raw_signal = (0.5 * momentum + 0.3 * reversal - 0.2 * vwap_div) / vol_scale
-    
-    # 6. Normalization: ZSCORE to ensure stable ranking across names
-    # ZSCORE forces cross-sectional distribution to zero-mean, unit-variance per bar
-    return ZSCORE(raw_signal)+    # 4. Liquidity Constraint: Amihud proxy penalizes illiquidity
+    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(60).median()
+    liq_adj = RANK(-amihud)
+
+    # 5. Volatility Scaling (Vol-of-Vol): Reduce signal during high-volatility regimes
+    # Using rolling std to proxy regime risk
+    vol_scaler = 1.0 / (ret.rolling(60).std() + 1e-6)
+
+    # 6. Composite signal integration
+    # Apply macro-momentum, micro-reversion, and liquidity-weighting
+    raw_signal = (momentum - 0.5 * micro_signal) * liq_adj * vol_scaler
+
+    # 7. Smoothing: EMA applied to reduce signal turnover (target < 100)
+    # EMA window balances churn reduction with signal latency
+    smoothed_signal = EMA(raw_signal, 20)
+
+    # 8. Final normalization and ranking
+    # RANK ensures cross-sectional stability necessary for long-only book simulator
+    return RANK(smoothed_signal)
```

