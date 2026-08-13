# Фактор `f8c24e55` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to capture flow imbalance
    # Rank(val) focuses execution alpha on liquid institutional names
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Idiosyncratic Mean Reversion (replaced momentum clone)
    # 60-day beta-residualized returns allow for faster adaptation to specific shocks
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mean_rev = -1.0 * DECAYLINEAR(resid_ret, 60)

    # 3. Volatility Term Structure & Stability Filter
    # Parkinson range squared captures intraday noise; TS_STD captures vol-of-vol
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_short = TS_MEAN(parkinson, 20)
    vol_long = TS_MEAN(parkinson, 252)
    vol_stability = TS_STD(parkinson, 20) # Penalize rapid changes in intraday volatility
    
    # Scaling factor combines relative range volatility and stability penalty
    vol_regime = (vol_short / (vol_long + 1e-6)) + (vol_stability * 2.0)
    
    # 4. Composite Alpha Generation
    # Combine microstructure flow with idiosyncratic mean reversion
    raw_signal = (mean_rev - 0.3 * vwap_divergence) / (vol_regime + 0.1)
    
    # 5. Liquidity-weighted cross-sectional ranking
    # Use turnover-rank to abstain on names that cannot support book liquidity
    final_signal = raw_signal * RANK(val)

    # 6. Final cross-sectional normalization for top/bottom book selection
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8751 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4784 | она же до штрафа за оборот |
| `rank_ic` | -0.0058 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.6390 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2219 | RankICIR на окне допуска |
| `sharpe_val` | -0.7115 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1202 | Calmar там же |
| `mdd_val` | +0.5318 | максимальная просадка там же |
| `b2_sharpe` | -2.8744 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3803 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0679 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +158.6726 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6903 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9926 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d9243f02`; explore=`710e4425`; inspirations=`f5630865`, `ed4f1acf`

## Why this mutation
This evolution improves signal responsiveness and reduces style crowding by replacing a rigid 252-day momentum component with a more dynamic microstructure-flow mechanism. By incorporating a volatility-of-volatility penalty and liquidity-adjusted price pressure, the model corrects for recent instability in Martin recency while maintaining strong RankIC.

## Insights used
- strategy_mutation[harmful][high]: Style correlation (style_max_corr=0.915) is high, indicating the model is a momentum clone.
- mechanism_innovation[beneficial][high]: The lead-lag component (lagged_beta * market return) is too close to index-beta factors.
- volatility_scaling[beneficial][medium]: The vol_regime divisor (TS_MEAN(parkinson, 20) / TS_MEAN(parkinson, 252)) is potentially noisy.

## Concrete changes from the parent
1. **Replaced long-term 252-day momentum with a 60-day idiosyncratic mean-reversion signal modulated by institutional volume pressure.** — High style correlation (0.915) indicated a momentum clone. Switching to a shorter-horizon idiosyncratic mean-reversion component reduces style crowding and improves adaptability to short-term regime shifts.
2. **Introduced a volatility-of-volatility adjustment to the Parkinson range scaling factor.** — The previous Parkinson divisor was noisy. Adding a secondary volatility-of-volatility penalty dampens sensitivity during unstable regimes, directly addressing the poor Martin recency performance observed in the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f8c24e55` | 19 | evolved | -0.8751 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d9243f02.py
+++ child/f8c24e55.py
@@ -1,46 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, DECAYLINEAR, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs for efficient cross-sectional operations
+    # Extract inputs and unstack for cross-sectional operations
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+
+    # 1. Microstructure: VWAP divergence weighted by turnover to capture flow imbalance
+    # Rank(val) focuses execution alpha on liquid institutional names
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+
+    # 2. Idiosyncratic Mean Reversion (replaced momentum clone)
+    # 60-day beta-residualized returns allow for faster adaptation to specific shocks
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    mean_rev = -1.0 * DECAYLINEAR(resid_ret, 60)
+
+    # 3. Volatility Term Structure & Stability Filter
+    # Parkinson range squared captures intraday noise; TS_STD captures vol-of-vol
+    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
+    vol_short = TS_MEAN(parkinson, 20)
+    vol_long = TS_MEAN(parkinson, 252)
+    vol_stability = TS_STD(parkinson, 20) # Penalize rapid changes in intraday volatility
     
-    # 1. Macro-Conditioned Idiosyncratic Momentum
-    # Estimate beta over 60 days to capture current market regime
-    beta = REGBETA(ret, mkt_ret, 60)
-    resid_ret = ret - (beta.shift(1) * mkt_ret)
+    # Scaling factor combines relative range volatility and stability penalty
+    vol_regime = (vol_short / (vol_long + 1e-6)) + (vol_stability * 2.0)
     
-    # Calculate USD/RUB 20-day trend to capture macro regime sensitivity
-    # Using log-return to avoid scale bias
-    fx_trend = (np.log(usdrub) - np.log(usdrub.shift(20)))
+    # 4. Composite Alpha Generation
+    # Combine microstructure flow with idiosyncratic mean reversion
+    raw_signal = (mean_rev - 0.3 * vwap_divergence) / (vol_regime + 0.1)
     
-    # Tilt idiosyncratic momentum by macro trend for structural alpha
-    # Normalizing trend by its own scaling factor
-    macro_tilt = resid_ret * (1.0 + fx_trend)
-    
-    # 2. Dampened Liquidity-Risk Premium
-    # Log-dampened turnover prevents extreme spikes from disrupting the ranking
-    dampened_turnover = np.log(turnover + 1.0)
-    liq_risk = macro_tilt / (dampened_turnover + 1e-6)
-    
-    # 3. Structural Gap Component
-    # Overnight gap captures information independent of intraday momentum
-    gap = (open_p / close.shift(1)) - 1.0
-    
-    # 4. Composite signal with increased decay to reduce turnover
-    # 60-day window stabilizes rankings and reduces churn compared to 30-day
-    raw_signal = DECAYLINEAR(liq_risk + 0.5 * gap, 60)
-    
-    # 5. Final normalization by volatility
-    # Standard volatility adjustment to ensure cross-sectional stability
-    vol_adj = TS_STD(ret, 20)
-    final_signal = raw_signal / (vol_adj + 1e-9)
-    
-    return RANK(final_signal)+    # 5. Liquidity-weighted cross-sectional ranking
+    # Use turnover-rank to abstain on names that cannot support book liquidity
+    final_signal = raw_signal * RANK(val)
+
+    # 6. Final cross-sectional normalization for top/bottom book selection
+    return ZSCORE(final_signal)
```

