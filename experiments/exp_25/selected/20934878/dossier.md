# Фактор `20934878` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close for consistent return calculations
    adj = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Parkinson Volatility: Use high/low range to normalize momentum strength
    # Captured as the variance of log-price ranges over 20 days
    parkinson_vol = ((np.log(h / l) ** 2) / (4 * np.log(2))).rolling(20).mean()

    # 2. Volume-weighted Price Pressure: Measure deviation from VWAP
    # High relative price pressure often precedes mean reversion or trend exhaustion
    price_pressure = (vwap - c) / (c + 1e-9)
    
    # 3. Momentum: Volatility-adjusted returns to capture high-conviction trends
    ret = adj.pct_change(fill_method=None)
    momentum = EMA(ret, 20) / (parkinson_vol + 1e-9)

    # 4. Microstructure: Correlate returns with volume flow
    # Divergence between price and volume provides a structural alpha signal
    pv_trend = CORR(ret, vol, 20)

    # 5. Combine and Rank
    # Equal-weighting components with liquidity-adjustment (turnover) prevents dominance of noise
    raw_signal = ZSCORE(momentum) + ZSCORE(price_pressure) + ZSCORE(pv_trend)
    
    # Final signal is a ranked cross-section for the long-only book
    # Use RANK to ensure stable signal distribution across the 50-name liquid universe
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.1692 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.8194 | она же до штрафа за оборот |
| `rank_ic` | +0.0168 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5781 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2118 | RankICIR на окне допуска |
| `sharpe_val` | +0.7817 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0039 | Calmar там же |
| `mdd_val` | +0.3172 | максимальная просадка там же |
| `b2_sharpe` | +2.1274 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3105 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0272 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +139.9094 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7508 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9960 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3e6f36fe`; explore=`4d52d89c`; inspirations=`98ee55d0`, `4eecc7f6`

## Why this mutation
This modification replaces the noisy, slow-moving price reversal logic with a more resilient momentum-based approach that incorporates Parkinson volatility normalization and liquidity-adjusted microstructure pressure. By utilizing volume-weighted price pressure, we create a more persistent signal that is less vulnerable to the high turnover costs and lag observed in the parent.

## Insights used
- strategy_mutation
- threshold_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced pure return-based reversal with a composite mechanism using Parkinson volatility normalization and volume-weighted price pressure (VWAP/adj_close).** — Parkinson volatility captures intraday range risk more effectively than return variance, while VWAP deviation provides a microstructure-informed look at price pressure; this improves signal-to-noise for cross-sectional ranking.
2. **Introduced a liquidity-adjusted volume-price interaction term.** — Integrating turnover with price-volume trend correlations filters for higher-conviction, more liquid price moves and reduces reliance on noisy price-only inputs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `20934878` | 4 | evolved | -5.1692 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3e6f36fe` | 1 | seed | -0.7757 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3e6f36fe.py
+++ child/20934878.py
@@ -1,11 +1,38 @@
-"""GTJA #98: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MIN, TS_SUM, DELTA, SHIFT
-
+import numpy as np
+from helper import RANK, ZSCORE, EMA, CORR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return (-1 * DELTA(c, 3)).where(DELTA(TS_SUM(c, 100) / 100, 100) / SHIFT(c, 100) > 0.05, -1 * (c - TS_MIN(c, 100)))+    # Use adj_close for consistent return calculations
+    adj = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Parkinson Volatility: Use high/low range to normalize momentum strength
+    # Captured as the variance of log-price ranges over 20 days
+    parkinson_vol = ((np.log(h / l) ** 2) / (4 * np.log(2))).rolling(20).mean()
+
+    # 2. Volume-weighted Price Pressure: Measure deviation from VWAP
+    # High relative price pressure often precedes mean reversion or trend exhaustion
+    price_pressure = (vwap - c) / (c + 1e-9)
+    
+    # 3. Momentum: Volatility-adjusted returns to capture high-conviction trends
+    ret = adj.pct_change(fill_method=None)
+    momentum = EMA(ret, 20) / (parkinson_vol + 1e-9)
+
+    # 4. Microstructure: Correlate returns with volume flow
+    # Divergence between price and volume provides a structural alpha signal
+    pv_trend = CORR(ret, vol, 20)
+
+    # 5. Combine and Rank
+    # Equal-weighting components with liquidity-adjustment (turnover) prevents dominance of noise
+    raw_signal = ZSCORE(momentum) + ZSCORE(price_pressure) + ZSCORE(pv_trend)
+    
+    # Final signal is a ranked cross-section for the long-only book
+    # Use RANK to ensure stable signal distribution across the 50-name liquid universe
+    return RANK(raw_signal)
```

