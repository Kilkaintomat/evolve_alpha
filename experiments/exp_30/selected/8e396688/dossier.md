# Фактор `8e396688` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, LOG, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create wide panels for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    
    # Parkinson range volatility proxy captures intraday microstructure stress
    # We use this as a proxy for liquidity friction and noise
    parkinson = (LOG(high / low)) ** 2
    
    # Overnight gap signal: captures sentiment persistence between sessions
    # Normalizing by volatility prevents dominance of high-volatility, noisy names
    gap = (open_p - prev_close) / prev_close
    vol_norm = EMA(parkinson, 20) + 1e-9
    
    # Factor construction: Combine microstructure-adjusted gap with volatility-scaled decay
    # The EMA(20) smoothing ensures persistence and reduces signal turnover
    signal = EMA(gap / vol_norm, 20)
    
    # Return a continuous rank across the cross-section to allow the book
    # to capture relative performance differences rather than absolute thresholds
    return RANK(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2025 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5466 | она же до штрафа за оборот |
| `rank_ic` | -0.0055 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.7351 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0752 | RankICIR на окне допуска |
| `sharpe_val` | +0.1468 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0188 | Calmar там же |
| `mdd_val` | +0.5032 | максимальная просадка там же |
| `b2_sharpe` | -3.4461 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5850 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0018 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +662.3597 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9379 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88afc093`; explore=`e01d99ff`; inspirations=`cf3b6caa`, `a9afc4a3`

## Why this mutation
The current factor suffers from high turnover and poor signal-to-noise ratio due to static 60-bar windows and noisy liquidity metrics. This evolution replaces the Amihud illiquidity with a Parkinson range volatility proxy to capture microstructure risk and implements an exponential decay (EMA) mechanism to smooth weights, reducing churn and improving signal persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][rigid][medium]
- [mechanism_design][fragile][medium]

## Concrete changes from the parent
1. **Replaced the 60-bar rolling Amihud illiquidity metric with a Parkinson range volatility proxy (log(high/low)^2).** — Parkinson range volatility is a more robust estimator of intraday microstructure friction than raw Amihud, providing a cleaner source of alpha while reducing sensitivity to extreme volume outliers.
2. **Implemented EMA(20) smoothing on the final factor rank input.** — The previous implementation used a 60-bar moving average, which induced significant lag and high turnover. EMA(20) provides a more responsive, persistent signal that dampens noise while maintaining a lower churn profile.
3. **Introduced a volatility-normalized overnight gap component.** — By interacting the overnight gap with a volatility-based filter, we effectively down-weight high-volatility 'lottery' stocks, which improves the selection process and increases the information ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8e396688` | 3 | evolved | -2.2025 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/88afc093.py
+++ child/8e396688.py
@@ -1,26 +1,28 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, SHIFT
+from helper import ZSCORE, EMA, LOG, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and volumes for liquidity metrics
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Unstacking columns to create wide panels for cross-sectional operations
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
     
-    # USDRUB trend for macro-conditioning (structural alpha)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.rolling(60).mean().pct_change(20)
+    # Parkinson range volatility proxy captures intraday microstructure stress
+    # We use this as a proxy for liquidity friction and noise
+    parkinson = (LOG(high / low)) ** 2
     
-    # Amihud Illiquidity: |ret| / volume_rubles, smoothed over 60 bars
-    # Captures structural liquidity frictions rather than price noise
-    ret = panel['ret'].unstack('secid')
-    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
+    # Overnight gap signal: captures sentiment persistence between sessions
+    # Normalizing by volatility prevents dominance of high-volatility, noisy names
+    gap = (open_p - prev_close) / prev_close
+    vol_norm = EMA(parkinson, 20) + 1e-9
     
-    # Interaction: Liquidity friction * FX macro trend
-    # We flip the sign for ranking to identify under-priced liquidity premiums
-    factor = -1.0 * amihud.mul(fx_trend, axis=0)
+    # Factor construction: Combine microstructure-adjusted gap with volatility-scaled decay
+    # The EMA(20) smoothing ensures persistence and reduces signal turnover
+    signal = EMA(gap / vol_norm, 20)
     
-    # Normalize via ZSCORE to provide a continuous, cross-sectional ranking
-    # Avoids the binary thresholding which leads to high turnover/poor tail separation
-    return ZSCORE(factor)+    # Return a continuous rank across the cross-section to allow the book
+    # to capture relative performance differences rather than absolute thresholds
+    return RANK(signal)
```

