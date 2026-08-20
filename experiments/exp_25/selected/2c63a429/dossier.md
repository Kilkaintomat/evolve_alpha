# Фактор `2c63a429` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure pressure: daily price deviation from VWAP
    # Captured as mean reversion against transaction-weighted liquidity
    pressure = (close / vwap) - 1.0

    # 2. Liquidity friction proxy: Amihud-like measure
    # Captures price impact per unit of trading volume as a measure of liquidity risk premium
    amihud = abs(ret) / (turnover + 1e-9)

    # 3. Volatility normalization: Parkinson range volatility
    # Standardizes the liquidity signal against intraday price range to identify regime-shifts
    parkinson = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = parkinson.rolling(window=20).mean()

    # 4. Composite signal combining pressure and liquidity-adjusted volatility
    # Helps isolate names with abnormal price impact or liquidity-driven mispricing
    raw_alpha = pressure * (amihud / (vol_smooth + 1e-9))

    # 5. Smoothing via DECAYLINEAR to reduce churn and improve stability
    # 60-bar window targets significant reduction in annual turnover costs and improves persistence
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # 6. Final RANK cross-sectional transformation for a stable alpha factor
    # Normalization ensures the factor remains within predictable bounds for book ranking
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.6248 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.5377 | она же до штрафа за оборот |
| `rank_ic` | +0.0119 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6340 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1772 | RankICIR на окне допуска |
| `sharpe_val` | +0.6119 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7818 | Calmar там же |
| `mdd_val` | +0.3394 | максимальная просадка там же |
| `b2_sharpe` | +0.2224 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0265 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0514 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.8074 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9705 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9786 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6788978b`; explore=`775c3483`; inspirations=`c3c2984d`, `a1b6756c`

## Why this mutation
I am combining the microstructure pressure insights from the high-performing parent with a new, robust liquidity-volatility signal inspired by the explorations of the underrepresented parent. By incorporating Parkinson range volatility and volume-based liquidity, I aim to improve the alpha predictive power while maintaining the stability and low-turnover benefits observed in the refined lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_reduction][beneficial][medium]
- [mechanism_innovation][beneficial][high]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity-volatility ratio to differentiate the alpha signal from crowded momentum clones.** — Incorporating liquidity friction proxies (Amihud) relative to price volatility (Parkinson) adds a structural alpha component that is less crowded than standard price-only momentum, which was previously a failure mode.
2. **Replaced the high-churn RSI momentum with a volume-weighted VWAP deviation smoothed by a 60-bar DECAYLINEAR filter.** — This change reduces the signal turnover (which is a primary component of the fitness penalty) while preserving the microstructure alpha, effectively extending the information decay horizon beyond the previously fragile 1.0-bar signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2c63a429` | 5 | evolved | -1.6248 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6788978b` | 4 | evolved | +1.3026 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1b347e06` | 1 | seed | +1.7740 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6788978b.py
+++ child/2c63a429.py
@@ -1,29 +1,38 @@
 from __future__ import annotations
 import pandas as pd
+import numpy as np
 from helper import DECAYLINEAR, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking data to wide format for cross-sectional operations
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    
+    ret = panel['ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
     # 1. Microstructure pressure: daily price deviation from VWAP
-    # This captures short-term liquidity exhaustion (mean reversion)
+    # Captured as mean reversion against transaction-weighted liquidity
     pressure = (close / vwap) - 1.0
-    
-    # 2. Macro-conditioning: 60-day USDRUB trend as a regime filter
-    # Scales the liquidity signal based on FX-implied market stress
-    macro_trend = usdrub - SHIFT(usdrub, 60)
-    
-    # 3. Composite signal: multiply pressure by macro regime
-    # Regime-adjusted alpha prevents the factor from blindly trading in all market conditions
-    raw_signal = pressure * macro_trend
-    
-    # 4. Smoothing via DECAYLINEAR to reduce churn and improve stability
-    # 60-bar window targets significant reduction in annual turnover costs
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
-    
-    # 5. Final RANK cross-sectional transformation for a stable alpha factor
-    # Normalization ensures the factor remains within a predictable bounds for book ranking
-    return RANK(smoothed_signal)+
+    # 2. Liquidity friction proxy: Amihud-like measure
+    # Captures price impact per unit of trading volume as a measure of liquidity risk premium
+    amihud = abs(ret) / (turnover + 1e-9)
+
+    # 3. Volatility normalization: Parkinson range volatility
+    # Standardizes the liquidity signal against intraday price range to identify regime-shifts
+    parkinson = (np.log(h / l) ** 2) / (4 * np.log(2))
+    vol_smooth = parkinson.rolling(window=20).mean()
+
+    # 4. Composite signal combining pressure and liquidity-adjusted volatility
+    # Helps isolate names with abnormal price impact or liquidity-driven mispricing
+    raw_alpha = pressure * (amihud / (vol_smooth + 1e-9))
+
+    # 5. Smoothing via DECAYLINEAR to reduce churn and improve stability
+    # 60-bar window targets significant reduction in annual turnover costs and improves persistence
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
+
+    # 6. Final RANK cross-sectional transformation for a stable alpha factor
+    # Normalization ensures the factor remains within predictable bounds for book ranking
+    return RANK(smoothed_alpha)
```

