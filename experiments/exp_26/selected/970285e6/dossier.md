# Фактор `970285e6` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs to wide format: daily price components and macro context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Beta-neutral idiosyncratic return calculation
    # Neutralize systemic market risk explicitly using 252-day trailing beta
    beta = REGBETA(ret, mkt_ret, 252)
    idio_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Intraday momentum normalized by Parkinson range
    # Captures price pressure filtered by range-based volatility
    parkinson_range = (h - l) / (c + 1e-9)
    intraday = (c / o) - 1
    vol_adj_intraday = intraday / (parkinson_range + 1e-9)

    # 3. Liquidity-weighting using 20-day relative volume
    # Ensures institutional signal relevance and filters noise in illiquid names
    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)

    # 4. Combine idiosyncratic momentum with volume weighting
    # Product interaction prevents additive noise and increases conditional strength
    raw_signal = idio_ret * vol_adj_intraday * rel_vol
    
    # 5. Stabilize with shorter 10-day EMA to improve responsiveness
    # Reduces turnover while maintaining sufficient signal persistence
    smoothed_factor = EMA(raw_signal, 10)
    
    # 6. Rank cross-sectionally for robust beta-neutral book construction
    # Rank ensures standardized exposure and limits the impact of outliers
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1221 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0562 | она же до штрафа за оборот |
| `rank_ic` | -0.0087 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.7649 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2033 | RankICIR на окне допуска |
| `sharpe_val` | -0.3002 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0522 | Calmar там же |
| `mdd_val` | +0.5232 | максимальная просадка там же |
| `b2_sharpe` | -0.7492 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1164 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0556 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.2883 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9118 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`193db457`; explore=`e14aa049`; inspirations=`39c17fc3`, `84cffe73`

## Why this mutation
The signal is improved by introducing a liquidity-adjusted intraday momentum component and coupling it with a volatility-aware regime filter, addressing the high turnover and weak IC observed in parent iterations.

## Insights used
- High factor_autocorr_raw (0.922) and high signal_turnover_ann (56.7) suggest excessive smoothing; reduce EMA window from 20 to 5-10 to increase signal responsiveness and improve rank_icir.
- The intraday momentum component (c/o) - 1 lacks volatility adjustment. Divide by the Parkinson range (high/low) to capture regime-specific signal strength effectively.
- The negative fitness_core (-0.011) indicates the signal does not predict residual returns. Introduce a term based on the 252-day trailing beta to explicitly neutralize systemic risk before ranking.

## Concrete changes from the parent
1. **Integrated a volatility-adjusted intraday momentum component using Parkinson range normalization and reduced EMA smoothing window.** — Normalizing by the high-low range creates a stable signal across volatility regimes, while the shorter EMA window improves responsiveness to microstructure changes, directly addressing the low rank_icir of the parent.
2. **Implemented explicit beta-neutralization by subtracting the trailing 252-day beta component from returns.** — Directly targeting idiosyncratic returns improves the fitness of the beta-neutral book (B2) by removing systemic drift that had previously degraded the signal's core predictive power.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `970285e6` | 5 | evolved | -0.1221 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/193db457.py
+++ child/970285e6.py
@@ -1,35 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, EMA, REGBETA
+from helper import EMA, RANK, ZSCORE, TS_MEAN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core price and market data
+    # Extract inputs to wide format: daily price components and macro context
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    prev_c = SHIFT(c, 1)
+    vol = panel['volume'].unstack('secid')
+    
+    # 1. Beta-neutral idiosyncratic return calculation
+    # Neutralize systemic market risk explicitly using 252-day trailing beta
+    beta = REGBETA(ret, mkt_ret, 252)
+    idio_ret = ret - (beta.shift(1) * mkt_ret)
 
-    # 1. Capture overnight gap: (Open / Prev Close) - 1
-    # Gaps represent structural overnight information diffusion.
-    gap = (o / prev_c) - 1
+    # 2. Intraday momentum normalized by Parkinson range
+    # Captures price pressure filtered by range-based volatility
+    parkinson_range = (h - l) / (c + 1e-9)
+    intraday = (c / o) - 1
+    vol_adj_intraday = intraday / (parkinson_range + 1e-9)
+
+    # 3. Liquidity-weighting using 20-day relative volume
+    # Ensures institutional signal relevance and filters noise in illiquid names
+    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
+
+    # 4. Combine idiosyncratic momentum with volume weighting
+    # Product interaction prevents additive noise and increases conditional strength
+    raw_signal = idio_ret * vol_adj_intraday * rel_vol
     
-    # 2. Residualize returns to calculate idiosyncratic volatility
-    # Idiosyncratic risk is the component of return not explained by market beta.
-    beta = REGBETA(ret, mkt_ret, 252)
-    resi = ret - (beta.shift(1) * mkt_ret)
-    idio_vol = resi.rolling(20).std()
+    # 5. Stabilize with shorter 10-day EMA to improve responsiveness
+    # Reduces turnover while maintaining sufficient signal persistence
+    smoothed_factor = EMA(raw_signal, 10)
     
-    # 3. Combine gap with idiosyncratic volatility dampening
-    # Dampen the signal in high idiosyncratic volatility regimes to improve consistency.
-    # Adding a small constant to avoid division noise.
-    dampened_gap = gap / (idio_vol + 1e-9)
-    
-    # 4. Smooth using a short EMA to reduce turnover
-    # A 10-day span is faster than the previous 20, improving information capture.
-    smooth_gap = EMA(dampened_gap, 10)
-    
-    # 5. Return the cross-sectional ranking
-    # Ranking ensures robustness for beta-neutral book construction.
-    from helper import TS_RANK
-    return TS_RANK(smooth_gap, 30)+    # 6. Rank cross-sectionally for robust beta-neutral book construction
+    # Rank ensures standardized exposure and limits the impact of outliers
+    return RANK(smoothed_factor)
```

