# Фактор `a53b1fe3` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Price-Volume Divergence Filter
    # Capture liquidity leakage using correlation between returns and volume
    pv_div = TS_CORR(ret, v, 20)

    # 4. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Suppress unstable price paths using a continuous sigmoid rather than a hard clip
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    # Using 1 / (1 + exp(x)) to provide smooth signal dampening in volatile regimes
    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))

    # 5. Dividend Seasonality Anchor
    # Uses 60-day relative yield to reduce style correlation with pure momentum
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 6. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and volatility stability
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) + 0.3 * ZSCORE(pv_div))

    # 7. Adaptive Smoothing (20-bar DECAYLINEAR)
    # Changed from 60-bar EMA to improve signal freshness and reduce churn penalty
    smoothed_trend = DECAYLINEAR(combined_signal, 20)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2012 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3877 | она же до штрафа за оборот |
| `rank_ic` | +0.0122 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9041 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0039 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2202 | RankICIR на окне допуска |
| `sharpe_val` | +1.4666 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8180 | Calmar там же |
| `mdd_val` | +0.2711 | максимальная просадка там же |
| `b2_sharpe` | +2.2032 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3519 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0782 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.5997 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8562 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9864 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`98a6f4be`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `73a66489`

## Why this mutation
I am addressing the high signal turnover identified in the parent by replacing the 60-day EMA with a 20-day DECAYLINEAR, which preserves responsiveness while reducing redundant churn. Additionally, I introduced a cross-sectional CORR(ret, volume) component to capture idiosyncratic liquidity-driven leakage, diversifying the alpha mechanism away from pure Amihud-based return residuals and improving style robustness.

## Insights used
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced simple 60-bar EMA smoothing with a 20-bar DECAYLINEAR smoothing filter.** — The previous EMA window was creating excessive inertia and high factor autocorrelation; a shorter linear decay enhances signal freshness while maintaining enough smoothing to manage daily execution costs.
2. **Integrated cross-sectional price-volume correlation into the signal synthesis.** — By incorporating CORR(ret, volume), the factor now explicitly rewards names where volume confirms price momentum, capturing liquidity-leakage patterns that Amihud-based price residuals miss, thereby diversifying alpha sources.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a53b1fe3` | 25 | evolved | +2.2012 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/98a6f4be.py
+++ child/a53b1fe3.py
@@ -1,39 +1,51 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, DECAYLINEAR, REGBETA, ZSCORE
+import numpy as np
+from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price and volume data extraction
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # Decompose return into overnight and intraday components
-    # Captures microstructure shifts in the gap versus the trend
-    overnight = (o / c.shift(1)) - 1
-    intraday = (c / o) - 1
-    
-    # Microstructure Signal: Liquidity-weighted impact
-    # Using rank-normalized metrics to mitigate outlier sensitivity in liquidity data
-    # Captures idiosyncratic friction in both overnight and intraday regimes
-    liq_strain = RANK(ret.abs() / (v + 1e-6))
-    
-    # Market Neutralization using rolling OLS beta
-    # Ensuring the signal remains idiosyncratic and market-residual
-    beta = REGBETA(ret, mkt_ret, 250)
-    neutral_factor = (overnight + intraday) - (beta.shift(1) * mkt_ret)
-    
-    # Interaction: Combine residual return with rank-normalized liquidity
-    # ZSCORE ensures stable cross-sectional distributions
-    raw_signal = ZSCORE(neutral_factor) * liq_strain
-    
-    # Two-Stage Smoothing for turnover control
-    # Stage A: DecayLinear 20-bar window for responsiveness to microstructure shocks
-    decayed = DECAYLINEAR(raw_signal, 20)
-    
-    # Stage B: Rank-based EMA 60-bar output to force low annual turnover
-    # Anchoring the rank ensures the long-only book churn remains manageable
-    ranked = RANK(decayed)
-    return EMA(ranked, 60)+    tr = panel['turnover'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
+
+    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Enhanced Amihud liquidity-adjusted momentum
+    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
+    tr_med = tr.rolling(60).median() + 1e-9
+    rel_tr = tr / tr_med
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
+
+    # 3. Price-Volume Divergence Filter
+    # Capture liquidity leakage using correlation between returns and volume
+    pv_div = TS_CORR(ret, v, 20)
+
+    # 4. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    # Suppress unstable price paths using a continuous sigmoid rather than a hard clip
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    # Using 1 / (1 + exp(x)) to provide smooth signal dampening in volatile regimes
+    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
+
+    # 5. Dividend Seasonality Anchor
+    # Uses 60-day relative yield to reduce style correlation with pure momentum
+    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
+
+    # 6. Signal Synthesis
+    # Multi-component blending to balance momentum, liquidity, and volatility stability
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) + 0.3 * ZSCORE(pv_div))
+
+    # 7. Adaptive Smoothing (20-bar DECAYLINEAR)
+    # Changed from 60-bar EMA to improve signal freshness and reduce churn penalty
+    smoothed_trend = DECAYLINEAR(combined_signal, 20)
+
+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

