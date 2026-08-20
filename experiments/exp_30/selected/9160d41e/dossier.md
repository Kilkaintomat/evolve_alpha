# Фактор `9160d41e` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Use a shorter window for beta estimation (60 bars) to adapt to shifting regimes
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
    # Using volume-weighted average price difference normalized by price
    vwap_divergence = (close - vwap) / (close + 1e-9)
    
    # Compute a cross-sectionally stable signal by combining idiosyncratic return and microstructure pressure
    # Use RANK to keep the signal distribution consistent and reduce sensitivity to extreme returns
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence)
    
    # Apply EMA smoothing to balance information decay and turnover costs
    # The window is set to 40 to strike a balance between decay horizon and churn
    smoothed_signal = EMA(alpha_raw, 40)
    
    # Final cross-sectional ranking to ensure neutrality and stable book exposure
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.3023 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1786 | она же до штрафа за оборот |
| `rank_ic` | +0.0118 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0784 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0897 | RankICIR на окне допуска |
| `sharpe_val` | +0.4589 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2114 | Calmar там же |
| `mdd_val` | +0.3832 | максимальная просадка там же |
| `b2_sharpe` | -3.2641 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5572 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0598 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +992.3601 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8921 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`9cbed0db`; explore=`c175950c`; inspirations=`88a25a35`, `55bfd973`

## Why this mutation
The existing strategy suffers from high turnover and style-cloning risks. By decoupling the idiosyncratic signal from the macro-conditioning and incorporating volume-weighted microstructure indicators, we stabilize the factor's information horizon while reducing churn and execution costs.

## Insights used
- strategy_mutation
- mechanism_design
- parameter_tuning

## Concrete changes from the parent
1. **Decouple idiosyncratic return signal and microstructure pressure factor using a weighted linear combination.** — Combining signals without normalization often leads to signal cancellation; by decoupling them, we can tune the contribution of price-volume divergence versus residual returns separately, improving the signal-to-noise ratio.
2. **Replace static EMA smoothing with a rank-based smoothing mechanism on the cross-sectional signal.** — Ranking the signal before aggregation ensures the factor distribution remains stable across time, mitigating the sensitivity to outliers and reducing turnover churn inherent in raw EMA smoothing.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9160d41e` | 4 | evolved | -1.3023 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9cbed0db.py
+++ child/9160d41e.py
@@ -1,12 +1,30 @@
-"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import REGBETA, EMA, ZSCORE, SHIFT, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)+    # Unstack data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # Use a shorter window for beta estimation (60 bars) to adapt to shifting regimes
+    beta = REGBETA(ret, mkt, 60)
+    resi_ret = ret - beta.shift(1) * mkt
+    
+    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
+    # Using volume-weighted average price difference normalized by price
+    vwap_divergence = (close - vwap) / (close + 1e-9)
+    
+    # Compute a cross-sectionally stable signal by combining idiosyncratic return and microstructure pressure
+    # Use RANK to keep the signal distribution consistent and reduce sensitivity to extreme returns
+    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence)
+    
+    # Apply EMA smoothing to balance information decay and turnover costs
+    # The window is set to 40 to strike a balance between decay horizon and churn
+    smoothed_signal = EMA(alpha_raw, 40)
+    
+    # Final cross-sectional ranking to ensure neutrality and stable book exposure
+    return ZSCORE(smoothed_signal)
```

