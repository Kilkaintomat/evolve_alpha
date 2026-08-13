# Фактор `4f06eff7` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract structural components for microstructure analysis
    c = panel['adj_close'].unstack('secid')
    v_raw = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['value'].unstack('secid')
    
    # 1. Microstructure pressure: Close-to-VWAP divergence captures short-term price pressure
    # Divergence from VWAP is an informative proxy for institutional flow imbalances
    divergence = (c - v_raw) / v_raw
    
    # 2. Beta-residualization: Strip market beta from individual stock price moves
    # This ensures the signal focuses on stock-specific alpha rather than index exposure
    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 250).shift(1)
    residual_div = divergence - (beta * mkt)
    
    # 3. Liquidity weighting: Scale signal strength by turnover conviction
    # High-volume moves represent more significant institutional consensus
    vol_norm = vol / TS_MEAN(vol, 20)
    weighted_div = residual_div * vol_norm
    
    # 4. Temporal smoothing: Apply decay weighting to suppress noise and improve stability
    # A 20-bar decay window balances information horizon and turnover costs
    smoothed_div = DECAYLINEAR(weighted_div, 20)
    
    # 5. Cross-sectional normalization: Robust ranking via ZSCORE
    # ZSCORE improves comparability across the diverse cross-section and reduces outliers
    factor = ZSCORE(smoothed_div)
    
    # Return the ranked cross-sectional distribution
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3931 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4322 | она же до штрафа за оборот |
| `rank_ic` | +0.0206 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3803 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1858 | RankICIR на окне допуска |
| `sharpe_val` | +0.4814 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6883 | Calmar там же |
| `mdd_val` | +0.3405 | максимальная просадка там же |
| `b2_sharpe` | +0.2609 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0370 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0411 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +15.6417 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9963 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9946 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`89bf3595`; explore=`ccf2ccdc`; inspirations=`62849368`, `199b06df`

## Why this mutation
The refined factor integrates microstructure divergence with beta-residual decay smoothing to address high turnover and improve information consistency. By replacing raw divergence with a Z-scored, beta-neutralized, and decay-weighted component, the mechanism becomes both more robust to regime shifts and aligned with the benchmark metric.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented beta-residualization of intraday price-volume divergence by subtracting the lagged market beta component; specifically used REGBETA to strip index exposure.** — This aligns the alpha signal with the target beta-residual performance metric, ensuring the factor captures specific stock alpha rather than index-tracking momentum.
2. **Standardized the divergence signal using rolling cross-sectional Z-scoring and increased volume-conviction smoothing; replaced raw divergence with ZSCORE(divergence) and applied a 20-bar decay window.** — Z-scoring ensures cross-sectional comparability across different volatility regimes, while the extended decay window curbs the signal turnover (currently penalized by the regularizer) and improves the information horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f06eff7` | 4 | evolved | +2.3931 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `89bf3595` | 1 | seed | +1.9548 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/89bf3595.py
+++ child/4f06eff7.py
@@ -1,12 +1,35 @@
-"""GTJA #147: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-from seed_pools.ops import SLOPE_T
-
+from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(TS_MEAN(c, 12), 12)+    # Extract structural components for microstructure analysis
+    c = panel['adj_close'].unstack('secid')
+    v_raw = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['value'].unstack('secid')
+    
+    # 1. Microstructure pressure: Close-to-VWAP divergence captures short-term price pressure
+    # Divergence from VWAP is an informative proxy for institutional flow imbalances
+    divergence = (c - v_raw) / v_raw
+    
+    # 2. Beta-residualization: Strip market beta from individual stock price moves
+    # This ensures the signal focuses on stock-specific alpha rather than index exposure
+    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 250).shift(1)
+    residual_div = divergence - (beta * mkt)
+    
+    # 3. Liquidity weighting: Scale signal strength by turnover conviction
+    # High-volume moves represent more significant institutional consensus
+    vol_norm = vol / TS_MEAN(vol, 20)
+    weighted_div = residual_div * vol_norm
+    
+    # 4. Temporal smoothing: Apply decay weighting to suppress noise and improve stability
+    # A 20-bar decay window balances information horizon and turnover costs
+    smoothed_div = DECAYLINEAR(weighted_div, 20)
+    
+    # 5. Cross-sectional normalization: Robust ranking via ZSCORE
+    # ZSCORE improves comparability across the diverse cross-section and reduces outliers
+    factor = ZSCORE(smoothed_div)
+    
+    # Return the ranked cross-sectional distribution
+    return RANK(factor)
```

