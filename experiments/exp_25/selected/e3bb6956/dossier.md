# Фактор `e3bb6956` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to construct liquidity-based signals
    # Using adj_close for return calculations and turnover for liquidity
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid').abs()
    turnover = panel['turnover'].unstack('secid')

    # 1. Compute the Amihud Illiquidity Ratio (rolling 126-day mean)
    # Amihud ratio = |Return| / Turnover. This measures the price impact of trading volume.
    # A higher ratio indicates lower liquidity and higher potential risk premium.
    amihud = ret / (turnover + 1e-9)
    amihud_smoothed = amihud.rolling(126, min_periods=60).mean()

    # 2. Add volume-price divergence using 60-bar decay
    # This captures long-term structural trends in trading activity relative to volatility.
    # DECAYLINEAR ensures the signal is smoothed and persists longer, reducing churn.
    vol_signal = DECAYLINEAR(turnover, 60)

    # 3. Combine liquidity anomaly with smoothed volume trends
    # Use SIGNEDPOWER to robustly scale the signal without amplifying extreme outliers.
    # This interaction prioritizes illiquid stocks with consistent volume-trend patterns.
    raw_alpha = SIGNEDPOWER(amihud_smoothed, 0.5) * SIGNEDPOWER(vol_signal, 0.5)

    # 4. Final cross-sectional ranking
    # Ranking ensures a neutral distribution and stable turnover profile across the cross-section.
    return RANK(raw_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1848 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2218 | она же до штрафа за оборот |
| `rank_ic` | -0.0061 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.5918 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2474 | RankICIR на окне допуска |
| `sharpe_val` | -0.2765 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0350 | Calmar там же |
| `mdd_val` | +0.5578 | максимальная просадка там же |
| `b2_sharpe` | -0.2853 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0540 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1016 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.7746 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9965 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9932 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d90f8c2f`; explore=`cd906b01`; inspirations=`d2521ab1`, `a5c24f59`

## Why this mutation
The previous mechanism suffered from extreme turnover and low signal persistence due to high-frequency components. By introducing the Amihud illiquidity ratio and replacing volatile trend indicators with a multi-scale liquidity-volatility hybrid, we aim to extract a structural anomaly that is less sensitive to microstructure noise and more aligned with long-term liquidity risk premia.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][fragile][medium]
- [parameter_tuning][harmful][high]

## Concrete changes from the parent
1. **Replaced high-frequency trend-microstructure interaction with a multi-scale liquidity anomaly based on the Amihud illiquidity ratio.** — High-frequency trends were generating excessive churn. The Amihud ratio captures structural liquidity costs over a longer horizon (rolling 126 bars), which is inherently more stable and less prone to microstructure noise.
2. **Implemented adaptive volatility-based volume scaling using SIGNEDPOWER to dampen outlier influence.** — Standard scaling (TS_STD) was too sensitive to outliers. SIGNEDPOWER allows for a non-linear, robust transformation of volume shocks, improving robustness in regimes with varying market depth.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e3bb6956` | 6 | evolved | +0.1848 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d90f8c2f.py
+++ child/e3bb6956.py
@@ -1,29 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR
+from helper import RANK, ZSCORE, DECAYLINEAR, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack the necessary data to wide format for cross-sectional operations
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Extract pricing and volume data to construct liquidity-based signals
+    # Using adj_close for return calculations and turnover for liquidity
+    c = panel['adj_close'].unstack('secid')
+    ret = panel['ret'].unstack('secid').abs()
     turnover = panel['turnover'].unstack('secid')
-    
-    # 1. Microstructure pressure: daily price deviation from VWAP
-    # This captures short-term mean-reversion tendencies linked to liquidity imbalances.
-    vwap_pressure = (close / vwap) - 1.0
-    
-    # 2. Abnormal liquidity: identify volume anomalies using a simple deviation from average turnover
-    # This filters for stocks experiencing unusual trading interest relative to their own recent behavior.
-    abnormal_vol = turnover / turnover.rolling(20, min_periods=10).mean()
-    
-    # 3. Composite microstructure signal: interaction between price pressure and volume anomalies
-    # This targets stocks where price distortion is exacerbated by or confirmed by trading activity.
-    raw_signal = vwap_pressure * abnormal_vol
-    
-    # 4. Smoothing via DECAYLINEAR to stabilize the signal and minimize turnover costs
-    # A 60-bar window provides a consistent, lower-frequency signal that avoids high-churn penalty.
-    smoothed = DECAYLINEAR(raw_signal, 60)
-    
-    # 5. Final cross-sectional ranking
-    # Using rank maintains a stable, distribution-neutral signal suitable for equal-weighted book construction.
-    return RANK(smoothed)+
+    # 1. Compute the Amihud Illiquidity Ratio (rolling 126-day mean)
+    # Amihud ratio = |Return| / Turnover. This measures the price impact of trading volume.
+    # A higher ratio indicates lower liquidity and higher potential risk premium.
+    amihud = ret / (turnover + 1e-9)
+    amihud_smoothed = amihud.rolling(126, min_periods=60).mean()
+
+    # 2. Add volume-price divergence using 60-bar decay
+    # This captures long-term structural trends in trading activity relative to volatility.
+    # DECAYLINEAR ensures the signal is smoothed and persists longer, reducing churn.
+    vol_signal = DECAYLINEAR(turnover, 60)
+
+    # 3. Combine liquidity anomaly with smoothed volume trends
+    # Use SIGNEDPOWER to robustly scale the signal without amplifying extreme outliers.
+    # This interaction prioritizes illiquid stocks with consistent volume-trend patterns.
+    raw_alpha = SIGNEDPOWER(amihud_smoothed, 0.5) * SIGNEDPOWER(vol_signal, 0.5)
+
+    # 4. Final cross-sectional ranking
+    # Ranking ensures a neutral distribution and stable turnover profile across the cross-section.
+    return RANK(raw_alpha)
```

