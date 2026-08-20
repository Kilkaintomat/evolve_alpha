# Фактор `d6a9c5f3` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, EMA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series and unstack to wide (begin x secid)
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Amihud-lite (log-spread / volume) to capture liquidity friction
    # High liquidity friction (high values) often predicts reversal or reduced momentum
    spread = np.log(h / (l + 1e-9))
    illiquidity = spread / (v + 1e-9)
    
    # 2. Reversion Signal: Price vs moving mean, normalized by dynamic volatility
    # Use 12-day mean as the baseline, scaled by dynamically rolling std dev
    mid = (h + l + c) / 3
    dynamic_scale = TS_STD(mid, 20)
    reversion = (mid - TS_MEAN(mid, 12)) / (dynamic_scale + 1e-9)
    
    # 3. Path Quality: Parkinson Range Volatility (20-day) 
    # Used to penalize noisy, low-conviction regimes in the factor ranking
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    
    # 4. Integrate components: combine reversion with liquidity and path quality
    # Use non-linear combination to favor persistent signals over transient jumps
    raw_signal = (reversion - 0.5 * ZSCORE(illiquidity)) / (parkinson + 1e-6)
    
    # 5. Decay-based Smoothing: replacing static EMA with DECAYLINEAR
    # This captures short-term information persistence more effectively than simple EMA
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # Return cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4051 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4884 | она же до штрафа за оборот |
| `rank_ic` | +0.0230 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8350 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0018 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2839 | RankICIR на окне допуска |
| `sharpe_val` | +1.2228 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6601 | Calmar там же |
| `mdd_val` | +0.2472 | максимальная просадка там же |
| `b2_sharpe` | +2.9715 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4235 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0450 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.3190 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9806 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`2b49ef61`; explore=`bb9e9dde`; inspirations=`19db83bc`, `98881900`

## Why this mutation
This factor improves upon the rigid parent by introducing a dynamic microstructure friction term (Amihud-style liquidity) and replacing static smoothing with a more responsive decay-based approach. The inclusion of Parkinson Range Volatility as a path-quality filter helps dampen noise, addressing the poor recent risk-adjusted performance observed in lineage.

## Insights used
- [strategy_mutation][beneficial][high]: Shift from pure price-based reversal to volume-conditioned flow dynamics to reduce turnover.
- [parameter_tuning][rigid][medium]: Replace with a dynamic scale like TS_STD.
- [strategy_mutation][fragile][medium]: Introduce a decay term on the mean reversion window (12) to favor more persistent, long-term trends over noisy short-term fluctuations.

## Concrete changes from the parent
1. **Introduced a liquidity-normalized volume-price flow component (Amihud approximation) to reduce turnover and add microstructure sensitivity.** — High autocorrelation and turnover were identified as key failure modes in the lineage. By conditioning signal flow on liquidity, the factor prioritizes names where price action is more 'information-rich' and reduces execution cost, aligning with the beneficial insight on volume-conditioned flow dynamics.
2. **Replaced static scaling with a dynamic Parkinson-volatility-normalized decay mechanism.** — Static scaling was brittle; normalizing by the 20-day Parkinson range volatility adapts to regime-specific price friction. Incorporating a decay-based smoothing (DECAYLINEAR) instead of a simple EMA allows for more nuanced capture of information decay as suggested by the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d6a9c5f3` | 14 | evolved | +2.4051 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2b49ef61` | 1 | seed | +1.7670 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2b49ef61.py
+++ child/d6a9c5f3.py
@@ -1,14 +1,37 @@
-"""GTJA #78: Guotai-Junan Alpha191 factor. Data: h l c."""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import RANK, ZSCORE, TS_MEAN, EMA, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 12)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 12)), 12))+    # Extract panel series and unstack to wide (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    
+    # 1. Microstructure: Amihud-lite (log-spread / volume) to capture liquidity friction
+    # High liquidity friction (high values) often predicts reversal or reduced momentum
+    spread = np.log(h / (l + 1e-9))
+    illiquidity = spread / (v + 1e-9)
+    
+    # 2. Reversion Signal: Price vs moving mean, normalized by dynamic volatility
+    # Use 12-day mean as the baseline, scaled by dynamically rolling std dev
+    mid = (h + l + c) / 3
+    dynamic_scale = TS_STD(mid, 20)
+    reversion = (mid - TS_MEAN(mid, 12)) / (dynamic_scale + 1e-9)
+    
+    # 3. Path Quality: Parkinson Range Volatility (20-day) 
+    # Used to penalize noisy, low-conviction regimes in the factor ranking
+    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
+    
+    # 4. Integrate components: combine reversion with liquidity and path quality
+    # Use non-linear combination to favor persistent signals over transient jumps
+    raw_signal = (reversion - 0.5 * ZSCORE(illiquidity)) / (parkinson + 1e-6)
+    
+    # 5. Decay-based Smoothing: replacing static EMA with DECAYLINEAR
+    # This captures short-term information persistence more effectively than simple EMA
+    smoothed = DECAYLINEAR(raw_signal, 20)
+    
+    # Return cross-sectional rank for long-only book participation
+    return RANK(smoothed)
```

