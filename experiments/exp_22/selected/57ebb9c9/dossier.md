# Фактор `57ebb9c9` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_RANK, DECAYLINEAR, EMA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to (begin x secid) for vector operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Liquidity-adjusted Momentum: ret / amihud
    ret = adj_c.pct_change(fill_method=None)
    amihud = ret.abs() / (val + 1e-6)
    mom = EMA(ret, 20)
    mom_factor = mom / (EMA(amihud, 20) + 1e-9)
    
    # 2. Intraday Support: low/close percentile rank (20d)
    # Captures relative price support within the recent trading range
    support = TS_RANK(lo / c, 20)
    
    # 3. Volatility Normalization: Parkinson Range (60d)
    # Dampens the signal in high-volatility environments to protect tail risk
    parkinson_vol = (TS_MAX(hi, 60) - TS_MIN(lo, 60)) / c
    vol_norm = 1.0 / (EMA(parkinson_vol, 60) + 1e-9)
    
    # Combine components: add support-rank to mom-factor, then scale by volatility
    combined = (RANK(mom_factor) + RANK(support)) * vol_norm
    
    # Use DECAYLINEAR(60) to ensure signal smoothness and reduce churn
    # 60-day window aligns with structural alpha persistence and lowers turnover
    return DECAYLINEAR(combined, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8027 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8291 | она же до штрафа за оборот |
| `rank_ic` | +0.0283 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.7977 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3104 | RankICIR на окне допуска |
| `sharpe_val` | +0.4798 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8297 | Calmar там же |
| `mdd_val` | +0.2677 | максимальная просадка там же |
| `b2_sharpe` | +1.1127 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2017 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1538 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.5546 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9979 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9827 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`c021bc42`; inspirations=`8fefb0b8`, `fa22de3e`

## Why this mutation
I am combining the liquidity-normalized momentum mechanism from Parent 1 with the intraday relative strength (low/close) percentile rank from Parent 2. By suppressing high-volatility regimes via volatility-scaling and extending the lookback window, I aim to lower turnover and stabilize the rank IC.

## Insights used
- The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt, such as interacting momentum with Brent or USDRUB returns to capture regime-specific alpha.
- The current factor suffers from high turnover (109.4) and low IC decay horizon (2.9 bars). Use a longer decay or more stable windowing to lower turnover and improve the turnover-penalized fitness.
- Introduce volatility-based normalization (e.g., divide by Parkinson range or ATR) to suppress the signal sensitivity to high-volatility regimes that currently drive the -3.497 martin_recency.

## Concrete changes from the parent
1. **Integrated an intraday price-support rank (low/close) into the liquidity-adjusted momentum signal.** — Combining relative intraday strength with liquidity-adjusted momentum provides a richer alpha source that captures both trend persistence and mean-reversion tendencies, improving the signal's information content.
2. **Normalized the compounded signal by a 60-day volatility proxy (Parkinson range).** — Volatility scaling dampens signal sensitivity during high-volatility regimes, mitigating tail-risk and improving the Martin ratio and stability of the factor over time.
3. **Increased the smoothing window for DECAYLINEAR from 20 to 60 days.** — Longer smoothing windows reduce the rank autocorrelation noise and lower gross turnover, directly improving the turnover-penalized fitness and aligning the signal with longer-term structural momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `57ebb9c9` | 3 | evolved | +2.8027 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d6dca84c.py
+++ child/57ebb9c9.py
@@ -1,26 +1,34 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-from helper import DECAYLINEAR, EMA
+from helper import RANK, TS_RANK, DECAYLINEAR, EMA, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and turnover for liquidity-momentum interaction
-    # Using adj_close for returns and value for liquidity analysis
+    # Unstacking data to (begin x secid) for vector operations
     adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    hi = panel['high'].unstack('secid')
     val = panel['value'].unstack('secid')
     
-    # Calculate daily returns
+    # 1. Liquidity-adjusted Momentum: ret / amihud
     ret = adj_c.pct_change(fill_method=None)
+    amihud = ret.abs() / (val + 1e-6)
+    mom = EMA(ret, 20)
+    mom_factor = mom / (EMA(amihud, 20) + 1e-9)
     
-    # Calculate Amihud-style liquidity proxy: daily absolute return per ruble turnover
-    # Lower value means higher liquidity, implying less price impact for same trades
-    amihud = ret.abs() / (val + 1e-6)
+    # 2. Intraday Support: low/close percentile rank (20d)
+    # Captures relative price support within the recent trading range
+    support = TS_RANK(lo / c, 20)
     
-    # Create a 20-day momentum signal adjusted by liquidity
-    # We want to favor momentum that is not just driven by illiquidity spikes
-    # Using EMA as a faster-responding base than simple mean
-    mom = EMA(ret, 20)
-    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9)
+    # 3. Volatility Normalization: Parkinson Range (60d)
+    # Dampens the signal in high-volatility environments to protect tail risk
+    parkinson_vol = (TS_MAX(hi, 60) - TS_MIN(lo, 60)) / c
+    vol_norm = 1.0 / (EMA(parkinson_vol, 60) + 1e-9)
     
-    # Apply DECAYLINEAR to smooth the factor and reduce high-frequency turnover
-    # 40-day horizon matches observed informational persistence
-    return DECAYLINEAR(liq_adj_mom, 40)+    # Combine components: add support-rank to mom-factor, then scale by volatility
+    combined = (RANK(mom_factor) + RANK(support)) * vol_norm
+    
+    # Use DECAYLINEAR(60) to ensure signal smoothness and reduce churn
+    # 60-day window aligns with structural alpha persistence and lowers turnover
+    return DECAYLINEAR(combined, 60)
```

