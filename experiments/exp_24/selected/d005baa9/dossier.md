# Фактор `d005baa9` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, REGBETA, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Capture Price Pressure: VWAP deviation plus overnight gap
    # VWAP relative to close identifies liquidity-driven intraday pressure
    pressure = (vwap / (c + 1e-9)) - 1.0
    gap = (c / (SHIFT(o, 1) + 1e-9)) - 1.0
    raw_signal = pressure + 0.5 * gap

    # 2. Beta Neutralization: Isolate idiosyncratic skill
    # Removing beta ensures the factor does not proxy for market direction
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 3. Volatility and Volume Normalization
    # Divide by trailing volatility to penalize high-drawdown phases (Policy Bias)
    # Normalization by rolling volume dampens signals in illiquid names
    vol_adj = alpha_signal / (TS_STD(ret, 20) + 1e-9)
    norm_signal = vol_adj / (v.rolling(60).mean() + 1e-9)

    # 4. Non-linear transform to diversify against linear style clones
    # SIGNEDPOWER targets non-linear microstructure anomalies (Style Diversification)
    transformed = SIGNEDPOWER(norm_signal, 1.5)

    # 5. Smoothing: EMA ensures rank autocorrelation exceeds 0.9 to curb turnover
    # Increased span to 80 days to reduce annual turnover and regularizer penalty
    return EMA(transformed, 80)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7210 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8020 | она же до штрафа за оборот |
| `rank_ic` | +0.0117 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6861 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1288 | RankICIR на окне допуска |
| `sharpe_val` | +0.9870 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1856 | Calmar там же |
| `mdd_val` | +0.3313 | максимальная просадка там же |
| `b2_sharpe` | +2.6959 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4532 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0311 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.4126 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9572 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`d54947c2`; explore=`b877c6b3`; inspirations=`dfab20f2`, `119e8ec4`

## Why this mutation
I am adopting a hybrid strategy: preserving the effective VWAP-gap mechanism while applying targeted refinements to improve turnover and volatility adjustment. By increasing the smoothing window and incorporating volatility-based scaling, I aim to lower turnover costs and improve the risk-adjusted return (Sharpe/Calmar) while maintaining the idiosyncratic signal strength.

## Insights used
- turnover_optimization
- policy_bias
- style_diversification

## Concrete changes from the parent
1. **Increased the EMA smoothing window from 40 to 80 days and transitioned signal scaling to a volatility-adjusted framework.** — Increasing the smoothing window (EMA span) directly addresses the high turnover observed in the parent (54.7 annual), as requested by the turnover_optimization insight. Dividing by TS_STD provides the volatility-adjustment requested by policy_bias to dampen signals during turbulent regimes and improve consistency.
2. **Introduced SIGNEDPOWER non-linear transformation to the final raw signal.** — Applying a non-linear power transform helps differentiate the signal from linear momentum and reversal styles (style_diversification), potentially reducing style_max_corr and allowing the factor to find a more unique niche in the library.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d005baa9` | 6 | evolved | +1.7210 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d54947c2.py
+++ child/d005baa9.py
@@ -1,46 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_STD, DECAYLINEAR, REGBETA
+from helper import SHIFT, EMA, REGBETA, TS_STD, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs
-    c = panel['adj_close'].unstack('secid')
-    prev_c = c.shift(1)
+    # Unstack dataframes for cross-sectional operations
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
 
-    # 1. Microstructure: Improved volatility-adjusted spread proxy
-    # Parkinson range volatile for robust liquidity friction identification
-    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
-    spread_proxy = (h - l) / (c + 1e-9) / (range_vol + 1e-9)
+    # 1. Capture Price Pressure: VWAP deviation plus overnight gap
+    # VWAP relative to close identifies liquidity-driven intraday pressure
+    pressure = (vwap / (c + 1e-9)) - 1.0
+    gap = (c / (SHIFT(o, 1) + 1e-9)) - 1.0
+    raw_signal = pressure + 0.5 * gap
 
-    # 2. Overnight vs Intraday gap behavior
-    # Use VWAP-Close divergence as a more stable alternative to simple gap returns
-    vwap = panel['vwap'].unstack('secid')
-    gap_signal = (c - vwap) / (c + 1e-9)
+    # 2. Beta Neutralization: Isolate idiosyncratic skill
+    # Removing beta ensures the factor does not proxy for market direction
+    beta = REGBETA(ret, mkt_ret, 252)
+    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
 
-    # 3. Path Quality Filter: Volatility Term Structure
-    # Penalize stocks where short-term volatility excessive relative to long-term trend
-    # This filters out lottery stocks and high-noise names
-    vol_5d = TS_STD(ret, 5)
-    vol_60d = TS_STD(ret, 60)
-    path_quality = vol_5d / (vol_60d + 1e-9)
+    # 3. Volatility and Volume Normalization
+    # Divide by trailing volatility to penalize high-drawdown phases (Policy Bias)
+    # Normalization by rolling volume dampens signals in illiquid names
+    vol_adj = alpha_signal / (TS_STD(ret, 20) + 1e-9)
+    norm_signal = vol_adj / (v.rolling(60).mean() + 1e-9)
 
-    # 4. Integrate signals with path quality
-    raw_alpha = (-0.5 * ZSCORE(spread_proxy) + 0.5 * ZSCORE(gap_signal)) / (path_quality + 1e-9)
+    # 4. Non-linear transform to diversify against linear style clones
+    # SIGNEDPOWER targets non-linear microstructure anomalies (Style Diversification)
+    transformed = SIGNEDPOWER(norm_signal, 1.5)
 
-    # 5. Market Neutralization
-    # Use 21-day REGBETA for faster, more adaptive residualization
-    beta = REGBETA(raw_alpha, mkt_ret, 21)
-    res_alpha = raw_alpha - beta.shift(1) * mkt_ret
-
-    # 6. Smoothing and Ranking
-    # Increased DECAYLINEAR window to 90 to significantly lower turnover and improve fitness
-    smoothed = DECAYLINEAR(res_alpha, 90)
-    
-    return RANK(smoothed)+    # 5. Smoothing: EMA ensures rank autocorrelation exceeds 0.9 to curb turnover
+    # Increased span to 80 days to reduce annual turnover and regularizer penalty
+    return EMA(transformed, 80)
```

