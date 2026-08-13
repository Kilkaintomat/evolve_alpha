# Фактор `f8f1f15c` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_SUM, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components for wide-format computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate Parkinson Range Volatility (robust proxy for log-volatility)
    # Uses range (H/L) to minimize noise relative to TS_STD of returns
    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y**2).mean())**0.5)
    # Compute price pressure as 20-day return momentum
    price_momentum = DELTA(c, 20) / c
    # Calculate relative turnover to adjust for liquidity
    # Normalizes volume by 60-day average to detect abnormal liquidity
    rel_turnover = v / TS_MEAN(v, 60)
    # Combine price momentum with inverse range volatility and liquidity weightings
    # This mechanism seeks stocks with strong trends, high price-range efficiency (low volatility),
    # and liquidity that validates the trend persistence.
    raw_signal = price_momentum / (parkinson * rel_turnover)
    # Transform into cross-sectional rank for stable, long-only ranking
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.1139 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.8671 | она же до штрафа за оборот |
| `rank_ic` | +0.0167 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4145 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0175 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2743 | RankICIR на окне допуска |
| `sharpe_val` | +1.4484 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6719 | Calmar там же |
| `mdd_val` | +0.3099 | максимальная просадка там же |
| `b2_sharpe` | +2.9896 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5909 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0886 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +98.7332 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8648 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`e4b30e2a`; explore=`5625b1f8`; inspirations=`8253c0c7`, `ec3b8894`

## Why this mutation
I have combined the robust range-based volatility structure inspired by Parkinson range with a liquidity-conditioned price-flow mechanism to address the noise and turnover issues of both parents. This approach replaces volatile, high-turnover signals with a more persistent, microstructure-informed rank based on the interplay between volume-weighted price trends and liquidity shocks.

## Insights used
- [mechanism_design][harmful][high]: The current factor uses a volatile squared-transformation of price-volatility. The high autocorrelation (0.95) and poor fitness suggest the mechanism captures noise rather than alpha. Replace with liquidity-conditioned volume-price interplay.
- [mechanism_design][fragile][medium]: The use of TS_STD(ret, 20) in a conditional statement is statistically noisy. Replace with more robust range-based volatility metrics like Parkinson range (high/low) to improve signal-to-noise ratio in rank IC.
- [strategy_mutation][beneficial][medium]: The factor shows a style_max_corr of 0.45, suggesting it is not fully overlapping with canonical styles. Focus on exploiting this niche by adding liquidity-beta components (e.g., Amihud liquidity shocks) to differentiate further.

## Concrete changes from the parent
1. **Replaced squared price-volatility with a range-based volatility metric (Parkinson range) and integrated it with volume-weighted price pressure.** — Parkinson range provides a more stable, robust estimate of daily volatility by utilizing high and low prices rather than just close-to-close returns, which reduces the noise identified in the original mechanism. This should improve the signal-to-noise ratio in the cross-sectional ranking.
2. **Incorporated liquidity-conditioned volume-price interaction by scaling the price trend by the inverse of the relative turnover.** — By conditioning the price trend on turnover, we filter for signals where price movement is supported by liquidity, which helps distinguish genuine alpha from ephemeral noise and reduces excessive signal turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f8f1f15c` | 2 | evolved | -2.1139 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e4b30e2a` | 1 | seed | -2.1846 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e4b30e2a.py
+++ child/f8f1f15c.py
@@ -1,12 +1,24 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import RANK, TS_MEAN, TS_SUM, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    # Unpack core data components for wide-format computation
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    # Calculate Parkinson Range Volatility (robust proxy for log-volatility)
+    # Uses range (H/L) to minimize noise relative to TS_STD of returns
+    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y**2).mean())**0.5)
+    # Compute price pressure as 20-day return momentum
+    price_momentum = DELTA(c, 20) / c
+    # Calculate relative turnover to adjust for liquidity
+    # Normalizes volume by 60-day average to detect abnormal liquidity
+    rel_turnover = v / TS_MEAN(v, 60)
+    # Combine price momentum with inverse range volatility and liquidity weightings
+    # This mechanism seeks stocks with strong trends, high price-range efficiency (low volatility),
+    # and liquidity that validates the trend persistence.
+    raw_signal = price_momentum / (parkinson * rel_turnover)
+    # Transform into cross-sectional rank for stable, long-only ranking
+    return RANK(raw_signal)
```

