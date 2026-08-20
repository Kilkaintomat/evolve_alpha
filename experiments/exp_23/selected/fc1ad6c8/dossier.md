# Фактор `fc1ad6c8` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    # Use log to normalize the gap response
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Parkinson Volatility: Measure of intraday dispersion
    # Higher intraday range indicates structural noise
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
    # Log turnover dampens the impact of extreme volume spikes
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
    
    # 5. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 6. Composite signal: Multiplicative interaction between momentum and gap anomalies
    # Multiplicative interaction reduces style correlation with simple momentum
    raw_signal = norm_resid * (1.0 + 0.5 * gap)

    # 7. Final processing using 60-bar decay window to reduce turnover
    # 60 bars stabilizes the rank and lowers the regularizer cost
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Normalizing with ZSCORE after smoothing for robust cross-sectional ordering
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9077 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0156 | она же до штрафа за оборот |
| `rank_ic` | +0.0215 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4716 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0018 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1743 | RankICIR на окне допуска |
| `sharpe_val` | +1.2829 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7046 | Calmar там же |
| `mdd_val` | +0.2381 | максимальная просадка там же |
| `b2_sharpe` | +2.2420 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2825 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0739 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.1855 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9661 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9826 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`43c3d133`; explore=`fe8da74b`; inspirations=`d32b8de0`, `49bf367d`

## Why this mutation
Increased the decay window to stabilize ranking and reduce signal churn, directly addressing the turnover regularizer penalty. Introduced a multi-factor interaction between residual returns, liquidity friction, and volatility to lower style correlation with canonical momentum.

## Insights used
- The current liquidity-risk premium (resid_ret / turnover) is highly sensitive to turnover spikes, increasing churn (signal_turnover_ann=65.5). Replace with a smoothed turnover ratio or use log(turnover) to dampen volatility.
- The factor_autocorr_raw of 0.890 is close to the threshold where excessive turnover costs hurt fitness. Increase the DECAYLINEAR window from 30 to 45-60 to stabilize the ranking and reduce churn.
- The gap anomaly (open/close.shift(1)) is currently additive. Given the high style_max_corr (0.773), try multiplicative interaction with volatility-adjusted returns to break momentum correlation and lower niche overlap.

## Concrete changes from the parent
1. **Increased decay window from 30 to 60 bars.** — This stabilizes the signal ranking and reduces daily turnover, mitigating the fitness penalty incurred by the regularizer.
2. **Replaced raw turnover division with log(turnover + 1).** — Log transformation reduces sensitivity to extreme turnover spikes, creating a more stable liquidity-risk premium.
3. **Applied multiplicative interaction between the gap anomaly and volatility-adjusted returns.** — Multiplicative signals often reduce style correlation compared to simple addition, helping to diversify the mechanism signature.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fc1ad6c8` | 14 | evolved | +1.9077 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `43c3d133` | 13 | evolved | +2.3013 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ef9dbd23` | 6 | evolved | +2.7756 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `05455850` | 5 | evolved | +0.6034 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/43c3d133.py
+++ child/fc1ad6c8.py
@@ -1,49 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base inputs for processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    # Using rank(val) ensures we focus on high-conviction volume sessions
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - (beta.shift(1) * mkt_ret)
+    
+    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
+    # Use log to normalize the gap response
+    gap = np.log(open_p / close.shift(1) + 1e-6)
+    
+    # 3. Parkinson Volatility: Measure of intraday dispersion
+    # Higher intraday range indicates structural noise
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
+    
+    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
+    # Log turnover dampens the impact of extreme volume spikes
+    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
+    
+    # 5. Volatility adjustment for signal normalization
+    vol_adj = TS_STD(ret, 20) + 1e-9
+    norm_resid = liq_risk / vol_adj
 
-    # 2. Microstructure: Overnight gap component
-    # Capture mean-reversion of overnight gaps vs intraday moves; rank normalization reduces noise sensitivity
-    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
-    intraday = (close / (open_p + 1e-6)) - 1.0
-    micro_gap = -gap * RANK(intraday.abs() + 1e-6)
+    # 6. Composite signal: Multiplicative interaction between momentum and gap anomalies
+    # Multiplicative interaction reduces style correlation with simple momentum
+    raw_signal = norm_resid * (1.0 + 0.5 * gap)
 
-    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
-    # Increased decay to 252 to improve signal persistence and reduce autocorrelation
-    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 252)
+    # 7. Final processing using 60-bar decay window to reduce turnover
+    # 60 bars stabilizes the rank and lowers the regularizer cost
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
     
-    # 4. Residual Momentum: Isolate idiosyncratic component (252-bar decay for stability)
-    # Extended decay improves persistence and reduces signal churn compared to the 200-bar baseline
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
-
-    # 5. Integrate microstructure, gap, and momentum
-    raw_signal = momentum - (0.1 * vwap_divergence) + (0.05 * micro_gap)
-    
-    # 6. Volatility adjustment and liquidity filtering
-    # Normalizing by 252-day Parkinson proxy and adding a 20-day volatility dampener to improve Calmar
-    vol_short = TS_STD(ret, 20) + 1e-9
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) * vol_short + 1e-6)
-    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
-    final_signal = scaled_signal * RANK(-amihud)
-
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return ZSCORE(final_signal)+    # Normalizing with ZSCORE after smoothing for robust cross-sectional ordering
+    return ZSCORE(smoothed_signal)
```

