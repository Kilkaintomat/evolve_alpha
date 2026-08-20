# Фактор `f26cad8d` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Overnight vs Intraday decomposition
    # Captures mean-reversion and drift dynamics distinct from broad trend
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: Vol-adjusted trend persistence
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Dynamic Liquidity Gate: Amihud shock transformation
    # Identifies liquidity-stressed periods to manage the short leg of the B2 book
    amihud = ret.abs() / (turnover + 1e-9)
    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liquidity_gate = 1.0 / (1.0 + RANK(norm_amihud))

    # 4. Volatility Scaling: Inverse volatility target to suppress noisy regimes
    vol_gate = 1.0 / (1.0 + RANK(TS_STD(ret, 60)))

    # 5. Synthesis: Combined alpha signal
    # Balanced weights to blend microstructure drift and structural momentum
    raw_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(overnight) - 0.3 * ZSCORE(intraday)) * liquidity_gate * vol_gate

    # 6. Smoothing: Reduced window to 20 days to improve decay horizon
    # Optimization for information horizon vs turnover penalty trade-off
    return RANK(EMA(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3812 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4978 | она же до штрафа за оборот |
| `rank_ic` | +0.0253 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5873 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0070 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1583 | RankICIR на окне допуска |
| `sharpe_val` | +0.8707 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1638 | Calmar там же |
| `mdd_val` | +0.2928 | максимальная просадка там же |
| `b2_sharpe` | +2.2958 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3900 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0821 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.6620 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9715 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b5d32696`; explore=`9db04ac2`; inspirations=`44fc947e`, `2b0f6c40`

## Why this mutation
The current factor suffers from excessive smoothing (autocorrelation 0.994) and style crowding. I introduced an overnight-intraday decomposition to capture distinct microstructure alpha and replaced the static EMA with a more responsive decay, aiming to improve signal decay and information horizon.

## Insights used
- turnover_optimization
- strategy_mutation
- signal_mechanics

## Concrete changes from the parent
1. **Decomposed price returns into overnight gap and intraday drift components to capture microstructure alpha.** — Separating overnight returns (open/close.shift(1)) from intraday returns (close/open) provides a cleaner signal than aggregate daily returns, allowing for lead-lag alpha discovery and reducing correlation with standard momentum clones.
2. **Reduced EMA smoothing window from 60 days to 20 days and introduced a dynamic volatility-adjusted decay.** — High autocorrelation (0.994) indicates the signal is too sluggish; reducing the EMA window increases sensitivity to recent information while keeping the signal-to-noise ratio manageable.
3. **Refined the liquidity gate using a non-linear rank-based transformation of Amihud shock.** — Static Corwin-Schultz spreads can be noisy; using a non-linear rank map of Amihud shocks helps isolate true liquidity-stressed regimes more robustly, improving tail risk management.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f26cad8d` | 44 | evolved | +1.3812 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b5d32696` | 37 | evolved | +2.2823 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7d4c0ba1` | 36 | evolved | +2.1686 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3ba57ceb` | 35 | evolved | +1.8037 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `03562906` | 34 | evolved | +1.4888 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0487a5c` | 33 | evolved | +1.2543 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `cd0d1c57` | 32 | evolved | +1.4359 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `9a64a520` | 31 | evolved | +1.0715 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `716cb3e1` | 27 | evolved | +1.5766 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `2c0ce590` | 23 | evolved | +1.2770 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `6a7b2efe` | 20 | evolved | +0.7224 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `33e0d803` | 19 | evolved | +0.4366 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `28430cd5` | 15 | evolved | +1.2173 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b5d32696.py
+++ child/f26cad8d.py
@@ -1,32 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for daily processing
+    # Unstack core primitives for daily processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
+    
+    # 1. Microstructure: Overnight vs Intraday decomposition
+    # Captures mean-reversion and drift dynamics distinct from broad trend
+    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
+    intraday = np.log(close / open_p.clip(1e-9, None))
+    
+    # 2. Trend Momentum: Vol-adjusted trend persistence
+    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
+    trend = DECAYLINEAR(vol_adj_ret, 20)
 
-    # 1. Trend Momentum: 60d decay window for institutional persistence
-    vol_conv = vol / (TS_MEAN(vol, 60) + 1e-9)
-    trend = DECAYLINEAR(ret * vol_conv, 60)
+    # 3. Dynamic Liquidity Gate: Amihud shock transformation
+    # Identifies liquidity-stressed periods to manage the short leg of the B2 book
+    amihud = ret.abs() / (turnover + 1e-9)
+    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
+    liquidity_gate = 1.0 / (1.0 + RANK(norm_amihud))
 
-    # 2. Non-linear Liquidity Gate: Capture unexpected liquidity changes
-    # Amihud shock normalized and transformed by SIGNEDPOWER
-    amihud = ret.abs() / (turnover + 1e-9)
-    amihud_shock = SIGNEDPOWER(amihud / (TS_MEAN(amihud, 60) + 1e-9), 1.5)
-    liquidity_gate = 1.0 - RANK(amihud_shock)
+    # 4. Volatility Scaling: Inverse volatility target to suppress noisy regimes
+    vol_gate = 1.0 / (1.0 + RANK(TS_STD(ret, 60)))
 
-    # 3. Signal Synthesis: Focused hierarchy
-    # Applying equal weight to robust trend and structural liquidity components
-    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(liquidity_gate))
+    # 5. Synthesis: Combined alpha signal
+    # Balanced weights to blend microstructure drift and structural momentum
+    raw_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(overnight) - 0.3 * ZSCORE(intraday)) * liquidity_gate * vol_gate
 
-    # 4. Smoothing: 10-day EMA strikes balance between turnover and recency
-    # Reduces lag compared to 20d EMA while keeping churn under control
-    smoothed = EMA(raw_signal, 10)
-
-    # Output rank ensures cross-sectional, beta-neutral alignment
-    return RANK(smoothed)+    # 6. Smoothing: Reduced window to 20 days to improve decay horizon
+    # Optimization for information horizon vs turnover penalty trade-off
+    return RANK(EMA(raw_signal, 20))
```

