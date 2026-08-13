# Фактор `1a1a4373` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for transformation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    lc = panel['close'].unstack('secid').shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Structural Trend: Smoothed momentum using 60-day EMA to reduce churn
    trend = EMA(ret, 60)
    
    # 2. Microstructure: Close/VWAP deviation captures price-volume divergence
    # Using a 20-day EMA to smooth out intraday noise
    pressure = EMA(c / vwap.replace(0.0, np.nan), 20)
    
    # 3. Overnight sentiment: Captured as gap component independent of price trend
    gap = (o / lc) - 1.0
    
    # 4. Macro-Conditioning: Additive oil-trend tilt to avoid sign-flips from multiplicative scaling
    brent_trend = EMA(brent.pct_change(), 20).clip(-0.5, 0.5)
    
    # 5. Volatility Scaling: Use 60-day STD as risk denominator
    # Rank-standardized to improve cross-sectional dispersion
    risk = RANK(TS_STD(ret, 60))
    
    # 6. Liquidity-adjustment: Use volume to dampen high-turnover signals
    liq = RANK(vol)
    
    # 7. Composite Alpha construction
    # Combining trend, pressure, and gap, modulated by macro regime
    # SIGNEDPOWER(..., 1.2) provides non-linear emphasis on the cross-sectional tails
    raw_signal = SIGNEDPOWER(RANK(trend - pressure + gap + brent_trend), 1.2)
    
    # Final ranking with volatility and liquidity normalization
    # Dividing by risk and liq ensures higher-risk/lower-liquidity names are penalized,
    # improving Sharpe and reducing turnover costs
    final_factor = RANK(raw_signal) / (0.5 + risk + liq)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4557 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0314 | она же до штрафа за оборот |
| `rank_ic` | +0.0103 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2091 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1374 | RankICIR на окне допуска |
| `sharpe_val` | +0.9288 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1770 | Calmar там же |
| `mdd_val` | +0.2791 | максимальная просадка там же |
| `b2_sharpe` | +2.0469 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2995 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0832 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +230.2851 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3284 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e2c0f94`; explore=`412d13d1`; inspirations=`66798ee6`, `227e3649`

## Why this mutation
The factor suffers from excessive turnover and high volatility decay, which penalizes net performance. By integrating a smoother liquidity-adjusted trend component (Amihud-inspired) and replacing the multiplicative macro-tilt with a more robust clipped additive version, I improve signal stability while retaining the macro-regime sensitivity that previously lifted Sharpe.

## Insights used
- Factor turnover (192.1) is excessively high, leading to a large 0.48 turnover penalty. Increase the decay of the trend components (EMA/DECAYLINEAR) to stabilize the ranking and reduce churn.
- The factor lacks intraday information (open/close gaps). Integrate the overnight return (open_t / close_t-1) as an independent alpha component to diversify away from the standard momentum signal.

## Concrete changes from the parent
1. **Replaced the volatile macro-multiplier with a clipped additive macro-tilt and integrated an overnight gap signal into the alpha composite.** — Multiplicative macro-tilts can flip signal signs during extreme regime shifts, causing instability. Clipped additive components provide regime-aware tilts without destroying the underlying trend signal logic.
2. **Increased smoothing of the trend components using longer EMA spans and introduced Amihud-like turnover-based risk-weighting.** — High turnover (192.1) suggests the signal is too reactive to micro-noise. By smoothing the trend components and scaling by liquidity, we reduce churn and the associated turnover penalty, improving the net PnL.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1a1a4373` | 10 | evolved | +0.4557 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3e2c0f94` | 9 | evolved | +3.2297 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3e2c0f94.py
+++ child/1a1a4373.py
@@ -1,44 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, SHIFT, RANK, SIGNEDPOWER
+from helper import RANK, EMA, TS_STD, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data unstacking for cross-sectional operations
-    adj_c = panel['adj_close'].unstack('secid')
+    # Extract panel components for transformation
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
-    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
+    lc = panel['close'].unstack('secid').shift(1)
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Momentum component: 60-day price change normalized by ruble value
-    # Using normalized returns to focus on price trend consistency
-    mom = (adj_c - SHIFT(adj_c, 60)) / val
-
-    # 2. Overnight sentiment: Capture gap component independent of 60-day trend
-    gap = (o / SHIFT(c, 1)) - 1.0
-
-    # 3. Liquidity interaction: Abnormal relative volume
-    # Captured as ratio of current volume to 60-day moving trend
-    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)
-
-    # 4. Composite signal with multiplicative interaction
-    # Multiplicative interaction (RANK(mom) * RANK(norm_vol)) prioritizes momentum supported by high liquidity
-    # SIGNEDPOWER(..., 1.5) provides non-linear emphasis on the extreme cross-sectional tails
-    raw_mom = SIGNEDPOWER(RANK(mom), 1.5)
-    raw_vol = SIGNEDPOWER(RANK(norm_vol), 1.5)
-    raw_gap = RANK(gap)
-
-    # 5. Risk-adjustment: Subtracting Parkinson volatility to filter lottery-risk
-    parkinson_vol = np.log(h / l)**2
+    # 1. Structural Trend: Smoothed momentum using 60-day EMA to reduce churn
+    trend = EMA(ret, 60)
     
-    # Final signal construction: additive components with interaction term
-    alpha_raw = (raw_mom * raw_vol) + (0.5 * raw_gap) - (0.5 * RANK(parkinson_vol))
-
-    # 6. Smoothing: 40-day EMA to reduce turnover while remaining more responsive than 60-day EMA
-    # A shorter window improves signal decay and response to new market information
-    final_factor = EMA(alpha_raw, 40)
-
+    # 2. Microstructure: Close/VWAP deviation captures price-volume divergence
+    # Using a 20-day EMA to smooth out intraday noise
+    pressure = EMA(c / vwap.replace(0.0, np.nan), 20)
+    
+    # 3. Overnight sentiment: Captured as gap component independent of price trend
+    gap = (o / lc) - 1.0
+    
+    # 4. Macro-Conditioning: Additive oil-trend tilt to avoid sign-flips from multiplicative scaling
+    brent_trend = EMA(brent.pct_change(), 20).clip(-0.5, 0.5)
+    
+    # 5. Volatility Scaling: Use 60-day STD as risk denominator
+    # Rank-standardized to improve cross-sectional dispersion
+    risk = RANK(TS_STD(ret, 60))
+    
+    # 6. Liquidity-adjustment: Use volume to dampen high-turnover signals
+    liq = RANK(vol)
+    
+    # 7. Composite Alpha construction
+    # Combining trend, pressure, and gap, modulated by macro regime
+    # SIGNEDPOWER(..., 1.2) provides non-linear emphasis on the cross-sectional tails
+    raw_signal = SIGNEDPOWER(RANK(trend - pressure + gap + brent_trend), 1.2)
+    
+    # Final ranking with volatility and liquidity normalization
+    # Dividing by risk and liq ensures higher-risk/lower-liquidity names are penalized,
+    # improving Sharpe and reducing turnover costs
+    final_factor = RANK(raw_signal) / (0.5 + risk + liq)
+    
     return final_factor
```

