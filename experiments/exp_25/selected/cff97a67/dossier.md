# Фактор `cff97a67` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: (Close - VWAP) / Close
    # Captured as a proxy for liquidity imbalances; use small epsilon to prevent division by zero
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight gap: (Open - PrevClose) / PrevClose
    # Captures overnight news and positioning risk; crucial for alpha outside core market hours
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 3. Volatility adjustment factor: 1 / TS_STD(ret, 20)
    # Normalizes signal across assets to penalize high-volatility, noisy regimes
    vol_adj = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    # Normalize components cross-sectionally to ensure equal contribution to signal power
    z_pressure = ZSCORE(pressure)
    z_gap = ZSCORE(gap)
    
    # 4. Combine components and apply volatility scaling
    # Scaling by vol_adj stabilizes the signal across different asset profiles
    combined = (z_pressure + z_gap) * vol_adj
    
    # 5. Smooth using DECAYLINEAR to reduce noise and enhance persistence
    # Increased window to 60 bars to lower signal turnover and improve rank autocorrelation
    smoothed = DECAYLINEAR(combined, 60)
    
    # Final ranking for cross-sectional signal generation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5245 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6373 | она же до штрафа за оборот |
| `rank_ic` | +0.0153 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3866 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0022 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1433 | RankICIR на окне допуска |
| `sharpe_val` | +1.0076 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2137 | Calmar там же |
| `mdd_val` | +0.3078 | максимальная просадка там же |
| `b2_sharpe` | +2.4572 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4115 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0775 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.1202 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9709 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9833 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`164def90`; explore=`39ca3e48`; inspirations=`72be62d8`, `a1b6756c`

## Why this mutation
I am combining microstructure-based VWAP pressure (from Parent 2) with volatility-adjusted scaling and a significantly longer DECAYLINEAR horizon to address the primary failure mode: high signal turnover. The new mechanism reduces churn while preserving the predictive power of microstructure anomalies through volatility renormalization.

## Insights used
- [strategy_mutation][harmful][high]: The current signal has high turnover (93.4 annual) and low rank autocorrelation (0.871). Reducing churn is essential; replace DECAYLINEAR(15) with a longer horizon or incorporate a non-linear stability filter.
- [mechanism_expansion][beneficial][high]: The factor captures overnight and intraday liquidity, but lacks volatility-adjusted scaling. Multiplying by 1/TS_STD(ret, 20) could improve risk-adjusted performance by penalizing high-volatility assets.
- [strategy_mutation][harmful][high]: Factor turnover is high (93.4) relative to the 0.9 autocorrelation threshold. Using SMA_CN(combined, 5, 20) for a smoother trend-following component might improve signal persistence.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 15 to 60 bars and added volatility-based scaling.** — Extending the smoothing horizon stabilizes the rank autocorrelation, directly addressing the high turnover issue (93.4). Adding 1/TS_STD(ret, 20) normalizes the signal against asset-specific volatility, improving risk-adjusted performance.
2. **Introduced a volatility-adjusted microstructure signal.** — Scaling the pressure and gap components by the inverse of rolling return volatility ensures that signals in highly volatile, noisy assets are penalized, transferring capital to more stable predictive opportunities.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cff97a67` | 5 | evolved | +0.5245 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `164def90` | 4 | evolved | -1.7986 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `23ee227e` | 3 | evolved | -0.8999 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3a2d0cf8` | 1 | seed | -1.4250 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/164def90.py
+++ child/cff97a67.py
@@ -1,32 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, REGBETA, SHIFT
+from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary inputs for return and risk calculation
+    # Unstack data for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    brent = panel['brent'].unstack('secid') # Exogenous macro context: oil price
     
-    # Estimate beta relative to market for residualization
-    # Using a standard 250-bar rolling window to ensure stability
-    beta = REGBETA(ret, mkt_ret, 250)
+    # 1. Microstructure pressure: (Close - VWAP) / Close
+    # Captured as a proxy for liquidity imbalances; use small epsilon to prevent division by zero
+    pressure = (c - vwap) / (c + 1e-9)
     
-    # Calculate beta-neutral residual returns to isolate stock-specific alpha
-    # Using a 1-bar lag for beta to prevent look-ahead bias
-    residual_ret = ret - (beta.shift(1) * mkt_ret)
+    # 2. Overnight gap: (Open - PrevClose) / PrevClose
+    # Captures overnight news and positioning risk; crucial for alpha outside core market hours
+    gap = (o - prev_c) / (prev_c + 1e-9)
     
-    # Capture macro-trend interaction: Brent oil price momentum
-    # Linking stock residuals to oil macro trends improves regime robustness
-    oil_trend = (brent / SHIFT(brent, 20)) - 1.0
+    # 3. Volatility adjustment factor: 1 / TS_STD(ret, 20)
+    # Normalizes signal across assets to penalize high-volatility, noisy regimes
+    vol_adj = 1.0 / (TS_STD(ret, 20) + 1e-9)
     
-    # Combine residual returns with oil-trend sensitivity
-    # This interaction identifies alpha sensitive to commodity-driven shocks
-    composite = residual_ret * oil_trend
+    # Normalize components cross-sectionally to ensure equal contribution to signal power
+    z_pressure = ZSCORE(pressure)
+    z_gap = ZSCORE(gap)
     
-    # Apply DECAYLINEAR smoothing to the signal to enforce persistence
-    # A 126-bar window reduces rank churn, keeping turnover costs low
-    smoothed = DECAYLINEAR(composite, 126)
+    # 4. Combine components and apply volatility scaling
+    # Scaling by vol_adj stabilizes the signal across different asset profiles
+    combined = (z_pressure + z_gap) * vol_adj
     
-    # Rank across cross-section to standardize and stabilize signals
+    # 5. Smooth using DECAYLINEAR to reduce noise and enhance persistence
+    # Increased window to 60 bars to lower signal turnover and improve rank autocorrelation
+    smoothed = DECAYLINEAR(combined, 60)
+    
+    # Final ranking for cross-sectional signal generation
     return RANK(smoothed)
```

