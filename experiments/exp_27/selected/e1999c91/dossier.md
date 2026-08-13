# Фактор `e1999c91` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vol = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity frictions which are often mean-reverting.
    # Using log of ratio squared as estimator for spread.
    spread_proxy = (np.log(high / low) ** 2)

    # 2. Volatility-weighting
    # Use TS_STD of close as a denominator to scale signal by regime volatility.
    # This prevents high-vol stocks from dominating the ranking noise.
    vol_norm = TS_STD(close, 20) + 1e-9
    
    # 3. Abnormal Liquidity component
    # Log-transform volume to reduce skewness and emphasize relative spikes.
    # Combining with spread_proxy captures liquidity-constrained price formations.
    raw_signal = (spread_proxy / vol_norm) * np.log(vol + 1e-6)

    # 4. Temporal smoothing (65 bars)
    # Extending decay reduces signal churn observed in lineage (autocorr 0.867 -> 0.9+).
    # This aligns the alpha horizon with the beta-neutral book execution lag.
    smoothed = DECAYLINEAR(raw_signal, 65)

    # 5. Final ranking for beta-neutrality
    # ZSCORE ensures stability of the book weights across the cross-section.
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.4661 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.4556 | она же до штрафа за оборот |
| `rank_ic` | +0.0179 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0923 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1523 | RankICIR на окне допуска |
| `sharpe_val` | +0.2603 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5226 | Calmar там же |
| `mdd_val` | +0.3443 | максимальная просадка там же |
| `b2_sharpe` | -0.5333 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0690 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0121 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +4.1919 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9863 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4dae2173`; explore=`faaa4c63`; inspirations=`598c0f6a`, `e334764e`

## Why this mutation
I am combining the microstructure-driven Corwin-Schultz spread with a volatility-weighted turnover signal to capture liquidity frictions while reducing the excessive turnover observed in the current lineage. By extending the decay window and introducing a volatility-scaling term, I aim to stabilize the ranking and improve the Martin ratio.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Incorporated Corwin-Schultz spread estimation (log(high/low)^2) to capture microstructure-driven reversals.** — The current lineage relies on momentum proxies; high-low range ratios act as a robust proxy for intraday liquidity friction, providing a non-momentum source of alpha.
2. **Extended DECAYLINEAR window from 20 to 65 bars and normalized by TS_STD.** — Increasing the decay window significantly reduces rank autocorrelation and turnover costs, while volatility-weighting prevents erratic price-jump regimes from dominating the ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e1999c91` | 5 | evolved | -1.4661 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4dae2173` | 1 | seed | -0.3385 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4dae2173.py
+++ child/e1999c91.py
@@ -1,14 +1,35 @@
-"""GTJA #96: Guotai-Junan Alpha191 factor. Data: c l h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return SMA_CN(SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1), 3, 1)+    # Unstacking primitives for vector processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    vol = panel['turnover'].unstack('secid')
+
+    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
+    # Captures liquidity frictions which are often mean-reverting.
+    # Using log of ratio squared as estimator for spread.
+    spread_proxy = (np.log(high / low) ** 2)
+
+    # 2. Volatility-weighting
+    # Use TS_STD of close as a denominator to scale signal by regime volatility.
+    # This prevents high-vol stocks from dominating the ranking noise.
+    vol_norm = TS_STD(close, 20) + 1e-9
+    
+    # 3. Abnormal Liquidity component
+    # Log-transform volume to reduce skewness and emphasize relative spikes.
+    # Combining with spread_proxy captures liquidity-constrained price formations.
+    raw_signal = (spread_proxy / vol_norm) * np.log(vol + 1e-6)
+
+    # 4. Temporal smoothing (65 bars)
+    # Extending decay reduces signal churn observed in lineage (autocorr 0.867 -> 0.9+).
+    # This aligns the alpha horizon with the beta-neutral book execution lag.
+    smoothed = DECAYLINEAR(raw_signal, 65)
+
+    # 5. Final ranking for beta-neutrality
+    # ZSCORE ensures stability of the book weights across the cross-section.
+    return ZSCORE(RANK(smoothed))
```

