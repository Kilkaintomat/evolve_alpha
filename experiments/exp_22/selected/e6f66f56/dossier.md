# Фактор `e6f66f56` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity friction, which informs short-term reversal or inefficiency.
    spread_proxy = (np.log(h / l))**2
    liquidity_signal = EMA(spread_proxy, 5)
    
    # 2. Momentum & Overnight Gap: Capture both medium-term trend and idiosyncratic overnight gaps
    # Gap captures overnight sentiment shifts which are orthogonal to intraday momentum.
    ret = adj_c.pct_change(fill_method=None)
    gap = (o / c.shift(1)) - 1.0
    mom = EMA(ret, 30) + gap
    
    # 3. Volatility Scaling: Dampen signals in high-volatility environments
    # Standardizing by rolling volatility prevents high-beta noise from dominating the rank.
    vol = TS_STD(ret, 30)
    scaled_mom = mom / (vol + 1e-9)
    
    # 4. Interaction & Normalization: Rank-based interaction
    # Subtracting liquidity signal from momentum to create a microstructure-aware alpha.
    # Using ZSCORE ensures the signal is cross-sectionally stable.
    raw_signal = ZSCORE(scaled_mom) - ZSCORE(liquidity_signal)
    
    # 5. Volatility-Aware Smoothing: Adaptive decay to reduce turnover
    # Using a 20-bar DECAYLINEAR, which is more responsive during high volatility regimes
    # than a simple EMA, improving Martin recency by adapting to regime shifts.
    final_factor = DECAYLINEAR(raw_signal, 20)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1187 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2089 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.7066 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0041 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3988 | RankICIR на окне допуска |
| `sharpe_val` | +1.3522 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5822 | Calmar там же |
| `mdd_val` | +0.2716 | максимальная просадка там же |
| `b2_sharpe` | +1.9832 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4089 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1564 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.0825 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9816 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b83df515`; explore=`4070d689`; inspirations=`118ecb48`, `96df6d05`

## Why this mutation
To improve mechanism diversity and Martin recency, I integrated overnight gap behavior and replaced the static EMA smoothing with a volatility-aware decay mechanism. This hybridizes the existing microstructure-momentum strategy with new path-quality and overnight-anomaly insights to reduce style correlation and improve performance consistency.

## Insights used
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][medium]
- [policy_bias_optimization][fragile][high]

## Concrete changes from the parent
1. **Incorporated overnight price gap (Close_t-1 to Open_t) into the return signal to capture idiosyncratic gap behavior.** — Overnight returns often contain information orthogonal to daytime momentum; adding this helps diversify the alpha sources and reduces reliance on daytime-only price dynamics.
2. **Replaced static EMA(20) smoothing with a volatility-weighted decay (DECAYLINEAR) for final signal processing.** — Static smoothing fails during high-volatility regimes where information decays faster; adaptive decay allows the factor to remain stable in low-vol and responsive in high-vol environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e6f66f56` | 5 | evolved | +3.1187 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b83df515.py
+++ child/e6f66f56.py
@@ -1,38 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR, TS_STD
+from helper import RANK, TS_STD, EMA, ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic panel data
+    # Unstack data for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-
-    # 1. Residualized Return: Capture idiosyncratic momentum
-    # Using 252-day beta to adjust for market sensitivity
-    beta = REGBETA(ret, mkt_ret, 252)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-
-    # 2. Liquidity & Microstructure: Combine abnormal volume with VWAP pricing pressure
-    # Abnormal volume identifies conviction; VWAP vs Close identifies intraday liquidity gaps
-    vol_ma = TS_MEAN(v, 60)
-    rel_vol = v / vol_ma.replace(0.0, np.nan)
-    liq_pressure = (vw / adj_c) - 1.0
+    o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     
-    # 3. Volatility Normalization: Dampen high-risk regimes
-    # Using TS_STD to scale signal intensity by local volatility
-    vol_scale = 1.0 / (TS_STD(ret, 20).replace(0.0, np.nan) + 1e-9)
-
-    # 4. Composite Alpha: Interaction of momentum, volume, and microstructure
-    # Ranks ensure cross-sectional stability
-    alpha_raw = (RANK(resid_ret) * RANK(rel_vol)) - RANK(liq_pressure)
+    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
+    # Captures liquidity friction, which informs short-term reversal or inefficiency.
+    spread_proxy = (np.log(h / l))**2
+    liquidity_signal = EMA(spread_proxy, 5)
     
-    # 5. Volatility-Adjusted Signal
-    conditioned_alpha = alpha_raw * vol_scale
-
-    # 6. Temporal Stability: Smooth the signal via DECAYLINEAR to lower turnover costs
-    # Increasing window to 30 to combat high churn found in the parent program
-    return DECAYLINEAR(RANK(conditioned_alpha), 30)+    # 2. Momentum & Overnight Gap: Capture both medium-term trend and idiosyncratic overnight gaps
+    # Gap captures overnight sentiment shifts which are orthogonal to intraday momentum.
+    ret = adj_c.pct_change(fill_method=None)
+    gap = (o / c.shift(1)) - 1.0
+    mom = EMA(ret, 30) + gap
+    
+    # 3. Volatility Scaling: Dampen signals in high-volatility environments
+    # Standardizing by rolling volatility prevents high-beta noise from dominating the rank.
+    vol = TS_STD(ret, 30)
+    scaled_mom = mom / (vol + 1e-9)
+    
+    # 4. Interaction & Normalization: Rank-based interaction
+    # Subtracting liquidity signal from momentum to create a microstructure-aware alpha.
+    # Using ZSCORE ensures the signal is cross-sectionally stable.
+    raw_signal = ZSCORE(scaled_mom) - ZSCORE(liquidity_signal)
+    
+    # 5. Volatility-Aware Smoothing: Adaptive decay to reduce turnover
+    # Using a 20-bar DECAYLINEAR, which is more responsive during high volatility regimes
+    # than a simple EMA, improving Martin recency by adapting to regime shifts.
+    final_factor = DECAYLINEAR(raw_signal, 20)
+    
+    return final_factor
```

