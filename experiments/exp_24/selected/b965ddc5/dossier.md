# Фактор `b965ddc5` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Price-Volume momentum core: Intraday mean reversion intensity
    # Range-based signal captures intraday volatility-adjusted price movement
    range_sig = ((h + l) / 2 - (h.shift(1) + l.shift(1)) / 2) * (h - l) / (v + 1e-9)

    # 2. Add structural price-volume correlation component
    # Helps capture volume-confirmed momentum, reducing noise in the signal
    pv_corr = CORR(ret, v, 20)

    # 3. Volatility normalization to manage tail risk (martin_recency)
    # Divide by trailing 20-day std of returns to dampen high-volatility regimes
    vol_scaler = ret.rolling(20).std() + 1e-9
    
    # 4. Synthesize and smooth alpha
    # Combining range-based anomaly with PV correlation and normalizing by volatility
    raw_alpha = (range_sig * (1.0 + 0.5 * pv_corr)) / vol_scaler
    
    # 5. Adaptive smoothing to reduce excessive turnover
    # Increased window to 40 bars to lower rank autocorrelation and improve fitness
    smoothed_alpha = EMA(raw_alpha, 40)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5605 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6868 | она же до штрафа за оборот |
| `rank_ic` | +0.0160 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7719 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2421 | RankICIR на окне допуска |
| `sharpe_val` | +0.8280 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0398 | Calmar там же |
| `mdd_val` | +0.3022 | максимальная просадка там же |
| `b2_sharpe` | +1.7075 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2434 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0862 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.5097 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8834 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`64e7c772`; explore=`fbf06af4`; inspirations=`58311449`, `54a33da6`

## Why this mutation
The current factor suffers from high turnover and poor risk-adjusted returns (martin_recency, MDD). I am introducing a volatility-scaled momentum core paired with a liquidity-adjusted volume component to improve signal stability and reduce drawdown, leveraging the insights from prior lineage regarding turnover reduction and volatility gating.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- Introduce a volatility-scaling component, such as dividing the signal by the trailing 20-day standard deviation of returns.
- Complement this by adding a multiplicative term: the correlation between price and volume (using helper.CORR) over a 20-day window.

## Concrete changes from the parent
1. **Implemented volatility-aware momentum scaling.** — Dividing the alpha signal by the trailing 20-day return standard deviation stabilizes the ranking against spikes in volatility, which helps improve Martin ratio and drawdown management.
2. **Incorporated price-volume correlation component.** — Adding a CORR(ret, volume, 20) term adds a structural price-volume interplay component, diversifying the momentum signal and improving the information content.
3. **Increased signal smoothing window.** — Expanding the smoothing window reduces high-frequency noise and lowers signal turnover, which directly reduces the turnover regularizer penalty and improves net performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b965ddc5` | 28 | evolved | +2.5605 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/64e7c772.py
+++ child/b965ddc5.py
@@ -1,14 +1,35 @@
-"""GTJA #68: Guotai-Junan Alpha191 factor. Data: h l v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import RANK, ZSCORE, CORR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return SMA_CN(((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / v, 15, 2)+    # Unstacking for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
+    # 1. Price-Volume momentum core: Intraday mean reversion intensity
+    # Range-based signal captures intraday volatility-adjusted price movement
+    range_sig = ((h + l) / 2 - (h.shift(1) + l.shift(1)) / 2) * (h - l) / (v + 1e-9)
+
+    # 2. Add structural price-volume correlation component
+    # Helps capture volume-confirmed momentum, reducing noise in the signal
+    pv_corr = CORR(ret, v, 20)
+
+    # 3. Volatility normalization to manage tail risk (martin_recency)
+    # Divide by trailing 20-day std of returns to dampen high-volatility regimes
+    vol_scaler = ret.rolling(20).std() + 1e-9
+    
+    # 4. Synthesize and smooth alpha
+    # Combining range-based anomaly with PV correlation and normalizing by volatility
+    raw_alpha = (range_sig * (1.0 + 0.5 * pv_corr)) / vol_scaler
+    
+    # 5. Adaptive smoothing to reduce excessive turnover
+    # Increased window to 40 bars to lower rank autocorrelation and improve fitness
+    smoothed_alpha = EMA(raw_alpha, 40)
+
+    # Final cross-sectional ranking
+    return RANK(smoothed_alpha)
```

