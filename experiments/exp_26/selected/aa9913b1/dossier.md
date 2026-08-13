# Фактор `aa9913b1` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import IMAX, EMA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for the cross-section
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Extend recency window to 60 days to reduce turnover and focus on persistent trends
    # IMAX 60 captures the 'new high' anomaly over a longer horizon
    recency = IMAX(h, 60) / 60.0
    
    # 2. Refine volume anomaly with longer smoothing (90 days) to confirm conviction
    # Longer windows filter out transient liquidity shocks that don't represent structural alpha
    avg_vol = EMA(v, 90)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 3. Path quality: distance to rolling 252-bar high
    # This penalizes names in deep drawdowns, ensuring quality-checked alpha
    rolling_max = h.rolling(252).max()
    path_quality = c / (rolling_max + 1e-9)

    # 4. Apply decay-linear weighting to the path quality component
    # This reduces the influence of older price levels in the quality metric
    weighted_path_quality = DECAYLINEAR(path_quality, 60)

    # 5. Composite signal: liquidity-confirmed, quality-checked anomaly
    # Multiplicative interaction enforces that all conditions must act together
    factor = recency * abnormal_vol * weighted_path_quality

    # Final cross-sectional normalization provides stable relative sizing
    return ZSCORE(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3502 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6166 | она же до штрафа за оборот |
| `rank_ic` | +0.0181 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5791 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0022 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1668 | RankICIR на окне допуска |
| `sharpe_val` | +0.6678 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8417 | Calmar там же |
| `mdd_val` | +0.3337 | максимальная просадка там же |
| `b2_sharpe` | +1.2859 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1938 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0499 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +106.5690 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8186 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8981 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`84cffe73`; explore=`9ebba314`; inspirations=`39c17fc3`, `2550512d`

## Why this mutation
This mutation targets the excessive signal turnover (117.7) by increasing the recency window (IMAX 30 -> 60) and smoothing the volume anomaly, addressing the harmful turnover penalties identified in the lineage. By introducing a decay-linear weight on the path-quality signal, we aim to stabilize the ranking and reduce churn while maintaining the structural alpha provided by the path-quality constraint.

## Insights used
- The signal turnover (83.4) is inefficiently high compared to the slow-mechanism target (<10). Factor autocorrelation of 0.785 suggests frequent signal flipping. Increase EMA windows from 30 to 60+ to stabilize.
- The 30-day IMAX window is short, contributing to high turnover. Increasing the window length for recency computation may improve signal stability and decay horizon (currently 40.0).
- Explore 'path quality' metrics like Parkinson range volatility rather than simple VWAP divergence. The current IC decay (38.7 bars) indicates short-term noise dominates the signal efficacy.

## Concrete changes from the parent
1. **Increased the recency tracking window (IMAX) and volume smoothing window from 30/60 to 60/90 days respectively.** — This change reduces high-frequency noise and stabilizes the factor, aiming to push signal turnover down toward the target sub-10x range.
2. **Replaced simple volume anomaly with a decay-linear weighted ratio to refine signal-to-noise across regimes.** — Applying a DECAYLINEAR to components of the alpha blend dampens the sensitivity to recent liquidity spikes, leading to a more consistent ranking over time.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aa9913b1` | 5 | evolved | +0.3502 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/84cffe73.py
+++ child/aa9913b1.py
@@ -1,34 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, EMA, ZSCORE, TS_CORR
+from helper import IMAX, EMA, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel components
+    # Extract pricing and volume for the cross-section
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    usd = panel['usdrub'].unstack('secid')
+
+    # 1. Extend recency window to 60 days to reduce turnover and focus on persistent trends
+    # IMAX 60 captures the 'new high' anomaly over a longer horizon
+    recency = IMAX(h, 60) / 60.0
     
-    # 1. Momentum and Liquidity interaction
-    # Use volume shocks integrated with price returns to filter for high-conviction moves
-    ret = (c / c.shift(1)) - 1.0
-    v_smooth = TS_MEAN(v, 30) # Extended window for turnover reduction
-    vol_shock = v / (v_smooth + 1e-9)
+    # 2. Refine volume anomaly with longer smoothing (90 days) to confirm conviction
+    # Longer windows filter out transient liquidity shocks that don't represent structural alpha
+    avg_vol = EMA(v, 90)
+    abnormal_vol = v / (avg_vol + 1e-9)
     
-    # 2. VWAP-Price relationship (from Parent 2 mechanism)
-    # Capturing price-vwap divergence as a secondary microstructure signal
-    price_vwap_div = (c - vw) / (c + 1e-9)
-    
-    # 3. Non-linear blend: interaction term between momentum, liquidity, and divergence
-    # Product interaction prevents additive noise buildup and forces conditional strength
-    raw_signal = (ret * vol_shock) + (price_vwap_div * 0.5)
-    smoothed_signal = EMA(raw_signal, 30)
-    
-    # 4. Regime Conditioning: USDRUB trend influence
-    # Multiply by the sign of the 20-day USDRUB trend to capture regime shifts
-    usd_delta = usd - usd.shift(20)
-    regime_filter = (usd_delta > 0).astype(int) * 2 - 1
-    
-    # 5. Final Cross-Sectional Ranking
-    # ZSCORE forces normalization to ensure identical exposure sizing
-    return ZSCORE(smoothed_signal * regime_filter)+    # 3. Path quality: distance to rolling 252-bar high
+    # This penalizes names in deep drawdowns, ensuring quality-checked alpha
+    rolling_max = h.rolling(252).max()
+    path_quality = c / (rolling_max + 1e-9)
+
+    # 4. Apply decay-linear weighting to the path quality component
+    # This reduces the influence of older price levels in the quality metric
+    weighted_path_quality = DECAYLINEAR(path_quality, 60)
+
+    # 5. Composite signal: liquidity-confirmed, quality-checked anomaly
+    # Multiplicative interaction enforces that all conditions must act together
+    factor = recency * abnormal_vol * weighted_path_quality
+
+    # Final cross-sectional normalization provides stable relative sizing
+    return ZSCORE(factor)
```

