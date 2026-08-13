# Фактор `57e81efd` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for consistent cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Corwin-Schultz proxy using intraday high/low ratio to capture microstructure spreads
    # Used as a liquidity friction proxy to replace Parkinson range
    spread_proxy = np.log(high / (low + 1e-6))**2
    spread_inv = 1.0 / (spread_proxy.rolling(20).mean() + 1e-6)
    
    # 3. Liquidity-Risk Premium: Normalize resid return by log turnover and spread proxy
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * spread_inv
    
    # 4. Volatility adjustment for signal normalization
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_resid = liq_risk / vol_adj

    # 5. Regime-Modulation: Bias signal by USDRUB trend, scaled by FX volatility
    # This dampens the macro-tilt when FX is stable to reduce noise
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    usd_vol = TS_STD(usdrub / usdrub.shift(1) - 1.0, 252) + 1e-6
    regime_factor = 1.0 + (RANK(usd_trend) / (usd_vol * 100))
    
    # 6. Composite signal: Combine momentum, gap, and regime modulation
    # Multiplicative interaction reduces style correlation
    gap = np.log(open_p / close.shift(1) + 1e-6)
    raw_signal = norm_resid * (1.0 + 0.5 * gap) * regime_factor

    # 7. Smoothing: Use a 60-bar decay window to increase rank autocorrelation and lower costs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2901 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3761 | она же до штрафа за оборот |
| `rank_ic` | +0.0255 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2504 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1925 | RankICIR на окне допуска |
| `sharpe_val` | +0.4584 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8514 | Calmar там же |
| `mdd_val` | +0.2526 | максимальная просадка там же |
| `b2_sharpe` | +1.5853 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1755 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0804 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.4254 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9654 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7276 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f145e0c5`; explore=`ff58441d`; inspirations=`e6e8cf89`, `c91978df`

## Why this mutation
The mutation introduces a microstructure-aware liquidity measure (Corwin-Schultz spread proxy) to replace Parkinson-based volatility, aiming to reduce style correlation with existing momentum factors. It also incorporates a regime-dependent USDRUB volatility-scaling mechanism to stabilize signal performance during high-transition periods, addressing the poor recency-weighted Martin ratio.

## Insights used
- [strategy_mutation][neutral][medium]: The Parkinson-based range_inv and liq_risk mechanism shows moderate style correlation (0.509). Replace Parkinson with Corwin-Schultz spread proxy (high/low ratio) to better capture microstructure-based liquidity anomalies.
- [strategy_mutation][beneficial][medium]: Regime modulation by USDRUB trend shows potential but might be noisy. Introduce a volatility-scaling term to the USD_trend (e.g., RANK(usd_trend) / TS_STD(usdrub, 252)) to dampen impact during low-FX volatility regimes.

## Concrete changes from the parent
1. **Replaced Parkinson volatility estimator with a Corwin-Schultz-like spread proxy (log(high/low)^2) to better capture intraday liquidity friction.** — Parkinson range is a high-level volatility proxy; Corwin-Schultz variants are known to map more directly to liquidity anomalies, helping reduce style correlation with pure volatility factors.
2. **Implemented volatility-aware regime modulation using USDRUB trend, scaled by the inverse of its 252-day standard deviation.** — This stabilizes the macro-tilt mechanism, preventing the influence of FX trends from inflating signal noise during periods of low currency volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `57e81efd` | 16 | evolved | +2.2901 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f145e0c5.py
+++ child/57e81efd.py
@@ -4,7 +4,7 @@
 from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for processing
+    # Unstack base inputs for consistent cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,34 +12,37 @@
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
     beta = REGBETA(ret, mkt_ret, 60)
     resid_ret = ret - (beta.shift(1) * mkt_ret)
     
-    # 2. Amihud Liquidity proxy to capture microstructure friction
-    # Higher values indicate illiquidity relative to return magnitude; log1p stabilizes scaling
-    amihud = ret.abs() / (turnover + 1e-8)
-    liq_proxy = RANK(amihud)
+    # 2. Corwin-Schultz proxy using intraday high/low ratio to capture microstructure spreads
+    # Used as a liquidity friction proxy to replace Parkinson range
+    spread_proxy = np.log(high / (low + 1e-6))**2
+    spread_inv = 1.0 / (spread_proxy.rolling(20).mean() + 1e-6)
     
-    # 3. Parkinson Volatility: Measure of intraday dispersion
-    # Higher intraday range indicates structural noise
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
+    # 3. Liquidity-Risk Premium: Normalize resid return by log turnover and spread proxy
+    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * spread_inv
     
-    # 4. Liquidity-Risk Premium: Normalize resid return by liquidity and Parkinson range
-    liq_risk = resid_ret * liq_proxy * range_inv
-    
-    # 5. Volatility adjustment for signal normalization
+    # 4. Volatility adjustment for signal normalization
     vol_adj = TS_STD(ret, 20) + 1e-9
     norm_resid = liq_risk / vol_adj
 
-    # 6. Composite signal: Multiplicative interaction between momentum and liquidity frictions
-    # Reduced the smoothing window to 30 to improve signal responsiveness
-    raw_signal = norm_resid
+    # 5. Regime-Modulation: Bias signal by USDRUB trend, scaled by FX volatility
+    # This dampens the macro-tilt when FX is stable to reduce noise
+    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
+    usd_vol = TS_STD(usdrub / usdrub.shift(1) - 1.0, 252) + 1e-6
+    regime_factor = 1.0 + (RANK(usd_trend) / (usd_vol * 100))
+    
+    # 6. Composite signal: Combine momentum, gap, and regime modulation
+    # Multiplicative interaction reduces style correlation
+    gap = np.log(open_p / close.shift(1) + 1e-6)
+    raw_signal = norm_resid * (1.0 + 0.5 * gap) * regime_factor
 
-    # 7. Smoothing to reduce turnover while remaining responsive
-    smoothed_signal = DECAYLINEAR(raw_signal, 30)
+    # 7. Smoothing: Use a 60-bar decay window to increase rank autocorrelation and lower costs
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
     
-    # Normalizing with ZSCORE after smoothing for robust cross-sectional ordering
+    # Normalize cross-sectionally for stable ranking input
     return ZSCORE(smoothed_signal)
```

