# Фактор `3f7fb113` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    # Use USDRUB as a macro-regime proxy for MOEX risk factors
    fx = panel['usdrub'].unstack('secid')
    # Calculate return and daily vol for scaling
    ret = c.pct_change()
    vol = TS_STD(ret, 20)
    # 1. Structural Momentum: 60-day return captures trend
    trend = (c / SHIFT(c, 60)) - 1
    # 2. Microstructure Gap: normalised by vol to ensure cross-sectional comparability
    gap = ((o / SHIFT(c, 1)) - 1) / (vol + 1e-6)
    # 3. Macro-Conditioning: Interaction with FX trend to capture external risk sensitivity
    fx_trend = (fx / SHIFT(fx, 20)) - 1
    # Composite alpha signal
    raw_alpha = (trend + gap) * (1.0 + fx_trend)
    # 4. Adaptive Smoothing: EMA with shorter span (20) to address excessive persistence
    # EMA prioritize recent data, improving martin_recency
    smoothed = EMA(raw_alpha, span=20)
    # 5. Cross-sectional rank output for beta-neutral book construction
    return smoothed.rank(axis=1, pct=True) - 0.5
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0357 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1491 | она же до штрафа за оборот |
| `rank_ic` | +0.0208 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1114 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0328 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1443 | RankICIR на окне допуска |
| `sharpe_val` | +1.2505 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7673 | Calmar там же |
| `mdd_val` | +0.2712 | максимальная просадка там же |
| `b2_sharpe` | +2.7701 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5693 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0650 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.3612 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9679 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`324bc5c7`; explore=`efd33ac7`; inspirations=`5e94e363`, `5c2d28f5`

## Why this mutation
I introduced a macro-volatility adjustment to the momentum signal to improve regime sensitivity and reduced the EMA smoothing window to increase responsiveness to recent market data. By combining price-trend with volatility-normalised microstructure signals, I aim to maintain the high fitness of the parent while improving the signal's ability to adapt to recent regime changes.

## Insights used
- The factor has excessive persistence (autocorr 0.999), causing it to miss short-term market regime shifts. Introduce a faster decay or a dynamic window multiplier to increase signal churn.
- The negative martin_recency (-3.556) indicates poor profit consistency over recent blocks. Replace the SMA_CN with a decay-weighted EMA to prioritize recent market information over old regimes.
- The model lacks macro-regime conditioning. Integrate a beta to Brent oil or USDRUB changes to reflect the market-specific risk factors of the MOEX index.

## Concrete changes from the parent
1. **Replaced fixed SMA with a decay-weighted EMA and integrated a macro-regime interaction term.** — Decay-weighted EMA improves recency-weighting, addressing the poor martin_recency score, while macro interaction terms allow the factor to adapt to shifts in underlying asset risks.
2. **Implemented volatility-normalised signal inputs.** — Normalizing returns by TS_STD dampens the impact of high-volatility spikes, which previously caused inconsistent performance across regime blocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3f7fb113` | 4 | evolved | +1.0357 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/324bc5c7.py
+++ child/3f7fb113.py
@@ -1,13 +1,27 @@
-"""GTJA #174: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_STD
-from seed_pools.ops import SMA_CN
-
+from helper import EMA, TS_STD, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return SMA_CN(TS_STD(c, 20).where(c > pc, 0.0), 20, 1)+    # Extract core market inputs
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    # Use USDRUB as a macro-regime proxy for MOEX risk factors
+    fx = panel['usdrub'].unstack('secid')
+    # Calculate return and daily vol for scaling
+    ret = c.pct_change()
+    vol = TS_STD(ret, 20)
+    # 1. Structural Momentum: 60-day return captures trend
+    trend = (c / SHIFT(c, 60)) - 1
+    # 2. Microstructure Gap: normalised by vol to ensure cross-sectional comparability
+    gap = ((o / SHIFT(c, 1)) - 1) / (vol + 1e-6)
+    # 3. Macro-Conditioning: Interaction with FX trend to capture external risk sensitivity
+    fx_trend = (fx / SHIFT(fx, 20)) - 1
+    # Composite alpha signal
+    raw_alpha = (trend + gap) * (1.0 + fx_trend)
+    # 4. Adaptive Smoothing: EMA with shorter span (20) to address excessive persistence
+    # EMA prioritize recent data, improving martin_recency
+    smoothed = EMA(raw_alpha, span=20)
+    # 5. Cross-sectional rank output for beta-neutral book construction
+    return smoothed.rank(axis=1, pct=True) - 0.5
```

