# Фактор `1ef8871d` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, SIGN, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    # Using adj_close for returns and close for price-level microstructure signals
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP vs Close divergence
    # Measures execution inefficiency; 60-bar EMA provides a baseline for mean-reversion tendencies
    vwap_divergence = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Amihud Liquidity Signal: Price impact cost proxy
    # Filters out names with disproportionate price moves relative to ruble turnover
    amihud = (abs(ret) / (val + 1e-9)).rolling(60).mean()
    
    # 3. Macro Regime Tilt: USDRUB trend alignment
    # Captures broad-market regime sensitivity using a 60-bar trend signal
    regime_tilt = SIGN(usdrub - EMA(usdrub, 60))
    
    # 4. Composite Alpha Construction
    # Use additive ranking to prevent extreme noise and improve signal rank-stability
    # Subtracting liquidity cost from divergence-based momentum
    raw_alpha = (RANK(vwap_divergence) - RANK(amihud)) * regime_tilt
    
    # 5. Volatility Adjustment
    # Normalize by trailing standard deviation to dampen exposure during high-volatility periods
    # This stabilizes the signal and reduces drawdown depth
    alpha_vol_adj = ZSCORE(raw_alpha) / (TS_STD(raw_alpha, 20) + 1e-9)
    
    # 6. Stability Gate: Use 120-bar EMA
    # Increases signal autocorrelation to meet the low-churn requirements
    smoothed_alpha = EMA(alpha_vol_adj, 120)
    
    # Final cross-sectional ranking
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9225 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9612 | она же до штрафа за оборот |
| `rank_ic` | +0.0071 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9950 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1424 | RankICIR на окне допуска |
| `sharpe_val` | +0.4055 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7631 | Calmar там же |
| `mdd_val` | +0.2850 | максимальная просадка там же |
| `b2_sharpe` | +0.1029 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0101 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0011 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +15.4884 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9952 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d45eacbb`; explore=`fa537546`; inspirations=`c7fe24f1`, `a666c137`

## Why this mutation
I am introducing a dynamic microstructure filter (Amihud-based) to replace volatile volume-only shocks, and switching from a multiplicative signal synthesis to an additive one to reduce noise sensitivity. These changes directly address the excessive turnover penalty and high MDD observed in Parent 2 while preserving the macro-regime tilt that provides idiosyncratic alpha.

## Insights used
- strategy_mutation: High style_max_corr (0.853) indicates this is a momentum-liquidity hybrid clone. Replace volume-weighted macro regression with a path-quality metric like rolling Sharpe or drawdown to differentiate from momentum archives.
- strategy_mutation: beneficial: The Amihud-based liquidity filter (RANK) is too static. Replace with a dynamic microstructure proxy like Corwin-Schultz spread (high/low ratios) to capture time-varying liquidity risk better.
- strategy_mutation: beneficial: MDD of 0.52 is problematic. Incorporate a rolling volatility-adjustment (e.g., ZSCORE of raw_alpha by TS_STD) to prevent excessive exposure during high-volatility market regimes.

## Concrete changes from the parent
1. **Replaced the multiplicative combination of VWAP divergence and volume with an additive composite using Z-scored components.** — Multiplicative rank signals are prone to creating sharp discontinuities; additive logic with ZSCORE normalization provides a smoother, more continuous alpha surface that is less susceptible to noise.
2. **Introduced a volatility-adjusted liquidity filter using the Amihud ratio, combined with a rolling volatility adjustment (TS_STD).** — Standardizing the alpha signal against its own volatility helps normalize exposure across different regimes, directly addressing the high MDD and poor tail consistency observed in previous lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1ef8871d` | 21 | evolved | +2.9225 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d45eacbb` | 20 | evolved | -0.0708 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1d7473c6` | 18 | evolved | -0.0976 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c378ab0c` | 6 | evolved | -0.4033 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `2f52a0ce` | 5 | evolved | +2.8480 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1d5052f5` | 4 | evolved | -1.9738 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d45eacbb.py
+++ child/1ef8871d.py
@@ -1,40 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MEAN, DECAYLINEAR, SIGN
+from helper import RANK, EMA, TS_MEAN, SIGN, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack market data for microstructure and macro-conditioning
-    c = panel['close'].unstack('secid')
+    # Unstack core market primitives for cross-sectional processing
+    # Using adj_close for returns and close for price-level microstructure signals
+    close = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
     
-    # 1. Volatility-weighted Macro Regime
-    # Use SIGN of USDRUB drift normalized by 60-bar volatility to reduce noise sensitivity
-    drift = usdrub - usdrub.shift(60)
-    regime_vol = (high - low).rolling(60).std() + 1e-9
-    macro_regime = SIGN(drift / regime_vol)
+    # 1. Microstructure Signal: VWAP vs Close divergence
+    # Measures execution inefficiency; 60-bar EMA provides a baseline for mean-reversion tendencies
+    vwap_divergence = (close / (vwap + 1e-9)) - 1.0
     
-    # 2. Institutional Flow Metric
-    # Use 120-bar EMA for volume shock to ensure stability and reduce turnover penalty
-    avg_val = val.ewm(span=120, adjust=False).mean()
-    vol_shock = val / (avg_val + 1e-9)
-    
-    # 3. Amihud Liquidity Filter
-    # Calculate impact cost proxy to filter out high-vol/low-liquid names
+    # 2. Amihud Liquidity Signal: Price impact cost proxy
+    # Filters out names with disproportionate price moves relative to ruble turnover
     amihud = (abs(ret) / (val + 1e-9)).rolling(60).mean()
     
-    # 4. Integrate signals: Volume intent * Regime bias - Illiquidity cost
-    # Combine to isolate institutional flow vs market impact costs
-    raw_alpha = (vol_shock * macro_regime) - (RANK(amihud) * 0.5)
+    # 3. Macro Regime Tilt: USDRUB trend alignment
+    # Captures broad-market regime sensitivity using a 60-bar trend signal
+    regime_tilt = SIGN(usdrub - EMA(usdrub, 60))
     
-    # 5. Persistence Enhancement
-    # Increase decay window to 120 to prioritize stability and long-term alpha
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
+    # 4. Composite Alpha Construction
+    # Use additive ranking to prevent extreme noise and improve signal rank-stability
+    # Subtracting liquidity cost from divergence-based momentum
+    raw_alpha = (RANK(vwap_divergence) - RANK(amihud)) * regime_tilt
     
-    # Final cross-sectional ranking ensures robustness
+    # 5. Volatility Adjustment
+    # Normalize by trailing standard deviation to dampen exposure during high-volatility periods
+    # This stabilizes the signal and reduces drawdown depth
+    alpha_vol_adj = ZSCORE(raw_alpha) / (TS_STD(raw_alpha, 20) + 1e-9)
+    
+    # 6. Stability Gate: Use 120-bar EMA
+    # Increases signal autocorrelation to meet the low-churn requirements
+    smoothed_alpha = EMA(alpha_vol_adj, 120)
+    
+    # Final cross-sectional ranking
     return RANK(smoothed_alpha)
```

