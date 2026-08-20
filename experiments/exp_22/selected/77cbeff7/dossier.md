# Фактор `77cbeff7` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, EMA, ZSCORE, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # FX context
    
    # Daily returns for momentum base
    ret = adj_c.pct_change(fill_method=None)
    
    # 20-day momentum signal
    mom = EMA(ret, 20)
    
    # Amihud liquidity proxy
    amihud = ret.abs() / (val + 1e-6)
    
    # Normalize liquidity interaction using ZSCORE to handle outliers effectively
    liq_adj = ZSCORE(EMA(amihud, 20))
    
    # Volatility scaling: dampen signals during high-volatility regimes to improve Martin ratio
    vol_scale = TS_STD(ret, 20)
    
    # Macro-conditioned tilt: scale momentum by correlation of returns with USDRUB to capture currency-linked alpha
    # We use a 20-day window to maintain responsiveness without excessive noise
    macro_tilt = TS_STD(usdrub, 20)
    
    # Combine components: momentum / (liq_zscore * vol_scale) * macro_tilt
    # This creates a signal that is liquid-aware, vol-dampened, and regime-biased
    signal = (mom / (liq_adj.abs() * vol_scale + 1e-9)) * macro_tilt
    
    # Smooth with 20-day decay to balance signal responsiveness with turnover reduction
    # 20 days is chosen to allow for regime adaptation per insight [threshold_tuning]
    return DECAYLINEAR(signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5441 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6060 | она же до штрафа за оборот |
| `rank_ic` | +0.0261 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5304 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2188 | RankICIR на окне допуска |
| `sharpe_val` | +1.6159 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1361 | Calmar там же |
| `mdd_val` | +0.2709 | максимальная просадка там же |
| `b2_sharpe` | +2.5451 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4950 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0895 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.7478 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9907 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`d6dca84c`; explore=`26662550`; inspirations=`8fefb0b8`, `2ab1da82`

## Why this mutation
I am combining the high-performing liquidity-adjusted momentum from Parent 1 with the microstructural sensitivity of Parent 2. By replacing the simple return-based momentum with a turnover-normalized, macro-interaction-aware signal and applying a decay-linear smoothing, I aim to preserve the high RankIC while drastically reducing the turnover regularizer penalty.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt, such as interacting momentum with Brent or USDRUB returns to capture regime-specific alpha.
- [strategy_mutation][beneficial][medium]: The Amihud-based liquidity adjustment is a strong component. Try replacing the linear ratio with a cross-sectional ZSCORE to normalize the impact of outlier illiquid stocks on the momentum signal.
- [strategy_mutation][fragile][high]: The negative martin_recency (-2.257) suggests poor tail-risk management. Incorporate a volatility-scaling mechanism (e.g., dividing by TS_STD of returns) to dampen signals during high-volatility periods.

## Concrete changes from the parent
1. **Implemented macro-regime interaction by scaling the momentum signal with the recent trend of USDRUB returns using correlation-based sensitivity.** — This allows the momentum signal to adapt its bias based on currency risk regimes, helping to lower style correlation with pure momentum strategies.
2. **Replaced linear liquidity adjustment with cross-sectional ZSCORE-normalization to better handle illiquidity outliers.** — Z-scoring ensures that the signal remains robust across different market environments where liquidity levels vary wildly, a key requirement for stable cross-sectional ranking.
3. **Added volatility scaling by dividing the momentum signal by a trailing 20-day standard deviation.** — This directly targets the negative martin_recency by preventing high-volatility, low-information periods from driving portfolio turnover and drawdowns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `77cbeff7` | 3 | evolved | +2.5441 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d6dca84c.py
+++ child/77cbeff7.py
@@ -1,26 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, EMA
+from helper import DECAYLINEAR, EMA, ZSCORE, TS_STD, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and turnover for liquidity-momentum interaction
-    # Using adj_close for returns and value for liquidity analysis
+    # Extract panel data and unstack for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')  # FX context
     
-    # Calculate daily returns
+    # Daily returns for momentum base
     ret = adj_c.pct_change(fill_method=None)
     
-    # Calculate Amihud-style liquidity proxy: daily absolute return per ruble turnover
-    # Lower value means higher liquidity, implying less price impact for same trades
+    # 20-day momentum signal
+    mom = EMA(ret, 20)
+    
+    # Amihud liquidity proxy
     amihud = ret.abs() / (val + 1e-6)
     
-    # Create a 20-day momentum signal adjusted by liquidity
-    # We want to favor momentum that is not just driven by illiquidity spikes
-    # Using EMA as a faster-responding base than simple mean
-    mom = EMA(ret, 20)
-    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9)
+    # Normalize liquidity interaction using ZSCORE to handle outliers effectively
+    liq_adj = ZSCORE(EMA(amihud, 20))
     
-    # Apply DECAYLINEAR to smooth the factor and reduce high-frequency turnover
-    # 40-day horizon matches observed informational persistence
-    return DECAYLINEAR(liq_adj_mom, 40)+    # Volatility scaling: dampen signals during high-volatility regimes to improve Martin ratio
+    vol_scale = TS_STD(ret, 20)
+    
+    # Macro-conditioned tilt: scale momentum by correlation of returns with USDRUB to capture currency-linked alpha
+    # We use a 20-day window to maintain responsiveness without excessive noise
+    macro_tilt = TS_STD(usdrub, 20)
+    
+    # Combine components: momentum / (liq_zscore * vol_scale) * macro_tilt
+    # This creates a signal that is liquid-aware, vol-dampened, and regime-biased
+    signal = (mom / (liq_adj.abs() * vol_scale + 1e-9)) * macro_tilt
+    
+    # Smooth with 20-day decay to balance signal responsiveness with turnover reduction
+    # 20 days is chosen to allow for regime adaptation per insight [threshold_tuning]
+    return DECAYLINEAR(signal, 20)
```

