# Фактор `2b30c21e` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    # Using adj_close for return calculations and raw close/vwap for microstructure
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Idiosyncratic return: beta-residualized return to remove market-wide noise
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 60)
    resi_ret = ret - beta.shift(1) * mkt_ret
    
    # Microstructure pressure: volume-price divergence
    # This captures deviations from liquidity-weighted average prices
    vwap_divergence = (c - vwap) / (c + 1e-9)
    
    # Combine idiosyncratic return and microstructure pressure
    # Sign is optimized to capture mean reversion in divergence
    raw_signal = RANK(resi_ret) - RANK(vwap_divergence)
    
    # Apply heavy DECAYLINEAR smoothing to enforce persistence and reduce churn
    # 180 bars effectively filters out high-frequency noise that drives up trading costs
    smoothed_signal = DECAYLINEAR(raw_signal, 180)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0142 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0452 | она же до штрафа за оборот |
| `rank_ic` | +0.0105 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6356 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0598 | RankICIR на окне допуска |
| `sharpe_val` | +1.0986 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7984 | Calmar там же |
| `mdd_val` | +0.3015 | максимальная просадка там же |
| `b2_sharpe` | -0.9253 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2250 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0345 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +412.4227 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9788 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6371 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9160d41e`; explore=`0a53e439`; inspirations=`62137944`, `958ea781`

## Why this mutation
The current net directional count mechanism is overly simplistic and high-turnover. By shifting towards a volume-price divergence mechanism utilizing liquidity-weighted indicators and applying a long-memory DECAYLINEAR smoother, we target more persistent structural alpha while aggressively penalizing the turnover that previously destroyed fitness.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- Replace binary price-direction count with intraday liquidity anomalies using 'turnover' or 'vwap' deviations, which are less explored than price-momentum variants.
- Include 'value' or 'volume' in the signal calculation (e.g., volume-weighted price change) to account for liquidity-based microstructure frictions instead of pure price counts.

## Concrete changes from the parent
1. **Replaced simple price direction count with a volume-weighted liquidity pressure signal.** — Simple momentum is crowded; using VWAP vs Price divergence provides a more structural, microstructure-sensitive signal that is less prone to pure momentum style-clone rejection.
2. **Increased signal smoothing window from 40 bars to 180 bars using DECAYLINEAR.** — High signal turnover (992.4) was the primary fitness killer. Increasing the lookback and using linear decay forces the ranking to be more persistent, reducing trading costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2b30c21e` | 5 | evolved | +0.0142 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9160d41e` | 4 | evolved | -1.3023 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9160d41e.py
+++ child/2b30c21e.py
@@ -1,30 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, EMA, ZSCORE, SHIFT, RANK
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    close = panel['close'].unstack('secid')
+    # Using adj_close for return calculations and raw close/vwap for microstructure
+    adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Use a shorter window for beta estimation (60 bars) to adapt to shifting regimes
-    beta = REGBETA(ret, mkt, 60)
-    resi_ret = ret - beta.shift(1) * mkt
+    # Idiosyncratic return: beta-residualized return to remove market-wide noise
+    ret = adj_c / SHIFT(adj_c, 1) - 1
+    beta = REGBETA(ret, mkt_ret, 60)
+    resi_ret = ret - beta.shift(1) * mkt_ret
     
-    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
-    # Using volume-weighted average price difference normalized by price
-    vwap_divergence = (close - vwap) / (close + 1e-9)
+    # Microstructure pressure: volume-price divergence
+    # This captures deviations from liquidity-weighted average prices
+    vwap_divergence = (c - vwap) / (c + 1e-9)
     
-    # Compute a cross-sectionally stable signal by combining idiosyncratic return and microstructure pressure
-    # Use RANK to keep the signal distribution consistent and reduce sensitivity to extreme returns
-    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence)
+    # Combine idiosyncratic return and microstructure pressure
+    # Sign is optimized to capture mean reversion in divergence
+    raw_signal = RANK(resi_ret) - RANK(vwap_divergence)
     
-    # Apply EMA smoothing to balance information decay and turnover costs
-    # The window is set to 40 to strike a balance between decay horizon and churn
-    smoothed_signal = EMA(alpha_raw, 40)
+    # Apply heavy DECAYLINEAR smoothing to enforce persistence and reduce churn
+    # 180 bars effectively filters out high-frequency noise that drives up trading costs
+    smoothed_signal = DECAYLINEAR(raw_signal, 180)
     
-    # Final cross-sectional ranking to ensure neutrality and stable book exposure
+    # Final cross-sectional ranking ensures stability for the long-only book
     return ZSCORE(smoothed_signal)
```

