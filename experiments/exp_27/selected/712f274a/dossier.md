# Фактор `712f274a` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import REGBETA, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create wide matrices indexed by (begin, secid)
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw daily return and market-neutral residual
    ret = close.pct_change()
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # Microstructure: VWAP-Close divergence as a signal of institutional pressure
    # VWAP / Close - 1 indicates whether the current session ended with price impact
    vwap_divergence = vwap / close - 1
    
    # Liquidity impact: daily range normalized by volume to proxy market impact per unit of effort
    # This captures microstructure frictions consistent with Amihud-like logic
    daily_range = (high - low) / close
    impact_proxy = daily_range / (volume / TS_MEAN(volume, 60) + 1e-9)
    
    # Combine divergence and impact as a refined signal
    # We rank components to ensure robust cross-sectional distribution
    signal = RANK(vwap_divergence) + RANK(impact_proxy)
    
    # Residualize the signal against market return components if alpha is dominated by beta
    # Here we perform a final ranking of the residualized alpha to ensure beta-neutrality in rank space
    return ZSCORE(signal - REGBETA(signal, mkt_ret, 60).shift(1) * mkt_ret)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.9955 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.7363 | она же до штрафа за оборот |
| `rank_ic` | -0.0215 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.7255 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2070 | RankICIR на окне допуска |
| `sharpe_val` | +0.0872 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2514 | Calmar там же |
| `mdd_val` | +0.5101 | максимальная просадка там же |
| `b2_sharpe` | -0.4142 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0726 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0638 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +103.6847 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9455 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a85a3af2`; explore=`a8cfd831`; inspirations=`01b29d01`, `fbbe88a5`

## Why this mutation
I have replaced the brittle, volume-only reliance with a multi-factor structural mechanism that integrates price-volume divergence (VWAP vs close) and microstructure-based liquidity proxies (Amihud-style impact). This design shifts the factor from a simple volatility metric to an actionable liquidity-pressure signal, while incorporating beta-neutrality via residualization as suggested.

## Insights used
- mechanism_oversimplification
- mechanism_design
- new_mechanism

## Concrete changes from the parent
1. **Implemented a dual-component signal combining VWAP-close divergence and price-impact liquidity estimation.** — Moving from a single volume-volatility metric to a price-volume-dislocation measure allows the factor to capture microstructure frictions, reducing the reliance on simple volume patterns which have proven harmful in past iterations.
2. **Introduced beta-residualization using REGBETA against the IMOEX market index.** — Ensures the factor captures stock-specific informational alpha rather than market exposure, aligning the mechanism with the fitness objective of a beta-neutral book.
3. **Normalized the impact signal using average daily volume and intraday price range.** — Normalizing by volume and price range (High-Low) makes the signal robust to different liquidity regimes and prevents extreme values from dominating the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `712f274a` | 2 | evolved | -3.9955 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a85a3af2` | 1 | seed | -0.9215 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a85a3af2.py
+++ child/712f274a.py
@@ -1,14 +1,35 @@
-"""GTJA #144: Guotai-Junan Alpha191 factor. Data: c pc val."""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from seed_pools.ops import COUNT, SUMIF
-
+from helper import REGBETA, RANK, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    val = panel["value"].unstack("secid")
-    pc = c.shift(1)
-    return SUMIF(np.abs(c / pc - 1) / val, c < pc, 20) / COUNT(c < pc, 20)+    # Unstacking columns to create wide matrices indexed by (begin, secid)
+    close = panel['adj_close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate raw daily return and market-neutral residual
+    ret = close.pct_change()
+    beta = REGBETA(ret, mkt_ret, 252)
+    residual_ret = ret - beta.shift(1) * mkt_ret
+    
+    # Microstructure: VWAP-Close divergence as a signal of institutional pressure
+    # VWAP / Close - 1 indicates whether the current session ended with price impact
+    vwap_divergence = vwap / close - 1
+    
+    # Liquidity impact: daily range normalized by volume to proxy market impact per unit of effort
+    # This captures microstructure frictions consistent with Amihud-like logic
+    daily_range = (high - low) / close
+    impact_proxy = daily_range / (volume / TS_MEAN(volume, 60) + 1e-9)
+    
+    # Combine divergence and impact as a refined signal
+    # We rank components to ensure robust cross-sectional distribution
+    signal = RANK(vwap_divergence) + RANK(impact_proxy)
+    
+    # Residualize the signal against market return components if alpha is dominated by beta
+    # Here we perform a final ranking of the residualized alpha to ensure beta-neutrality in rank space
+    return ZSCORE(signal - REGBETA(signal, mkt_ret, 60).shift(1) * mkt_ret)
```

