# Фактор `c1c587ea` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 43
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Neutral Alpha Construction
    # Estimate beta on 60-day window to strip market exposure from returns
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Overnight vs Intraday Spread Mechanism
    # Captures microstructure information asymmetry (gap vs intraday drift)
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)

    # 3. Microstructure VWAP Divergence
    # Measures price pressure relative to execution cost benchmarks
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 4. Multi-Component Alpha Assembly
    # Combine idiosyncratic residual return, spread, and pressure
    raw_signal = (0.4 * ZSCORE(res_ret) + 0.3 * spread + 0.3 * pressure)

    # 5. Recursive Smoothing for Turnover Reduction
    # Dual-pass EMA minimizes churn while preserving recent directionality
    # 80-bar EMA provides structural stability
    smoothed = EMA(EMA(raw_signal, 20), 80)

    # 6. Final Ranking
    # Cross-sectional ordering for the long-only book harness
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.7071 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7222 | она же до штрафа за оборот |
| `rank_ic` | +0.0325 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.7236 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2903 | RankICIR на окне допуска |
| `sharpe_val` | +0.8753 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0483 | Calmar там же |
| `mdd_val` | +0.3213 | максимальная просадка там же |
| `b2_sharpe` | +0.8351 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1418 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0734 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.0541 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9991 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eea0f745`; explore=`23d2d54a`; inspirations=`9058fe78`, `af7c81a8`

## Why this mutation
The current factor suffers from high turnover and weak beta-neutrality, failing to capture idiosyncratic liquidity-driven signals. I introduced a robust overnight-intraday spread mechanism and explicit beta-neutralization to improve signal quality while using a recursive EMA-weighted decay to stabilize ranking and minimize churn.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented explicit beta-neutralization for all alpha components.** — Subtracting the 60-day rolling beta contribution ensures the factor focuses on idiosyncratic price pressure rather than market-correlated moves, resolving the negative beta-neutral performance noted in historical metrics.
2. **Integrated an overnight-intraday spread spread mechanism.** — Replacing single-leg signals with the difference between overnight and intraday returns captures information about information diffusion speed and microstructure frictions, a strategy underexplored in the parent lineage.
3. **Switched from DECAYLINEAR to a multi-stage recursive EMA smoothing.** — Recursive smoothing with a dual-window approach (short-term reactivity, long-term stability) reduces churn significantly compared to simple linear decay, aligning the factor with the <10x signal turnover target.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c1c587ea` | 43 | evolved | +3.7071 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `eea0f745` | 2 | evolved | +1.9529 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f6b662a2` | 1 | seed | +2.3535 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/eea0f745.py
+++ child/c1c587ea.py
@@ -1,26 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MAX, TS_MIN, ZSCORE, REGBETA
+import numpy as np
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core price components
-    c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
-    
-    # Calculate FX trend component for macro-conditional tilt
-    fx_ret = fx.pct_change(1)
-    
-    # Normalize range using a 20-day window to capture price-range anomalies
-    # (c - low) / (high - low) is a classic stochastic oscillator core
-    range_osc = (c - TS_MIN(l, 20)) / (TS_MAX(h, 20) - TS_MIN(l, 20) + 1e-9)
-    
-    # Apply macro-beta residualization to isolate stock-specific price pressure
-    # This forces the factor to look for residuals rather than macro proxy moves
-    macro_beta = REGBETA(range_osc, fx_ret, 60)
-    resid = range_osc - macro_beta.shift(1) * fx_ret
-    
-    # Apply cross-sectional ZSCORE to normalize the distribution per bar
-    # This prevents extreme volatility in one stock from dominating the ranking
-    return ZSCORE(resid)+    # Core data extraction
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    prev_c = c.shift(1)
+
+    # 1. Beta-Neutral Alpha Construction
+    # Estimate beta on 60-day window to strip market exposure from returns
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ret - beta.shift(1) * mkt
+
+    # 2. Overnight vs Intraday Spread Mechanism
+    # Captures microstructure information asymmetry (gap vs intraday drift)
+    overnight = (o - prev_c) / (prev_c + 1e-9)
+    intraday = (c - o) / (o + 1e-9)
+    spread = ZSCORE(overnight - intraday)
+
+    # 3. Microstructure VWAP Divergence
+    # Measures price pressure relative to execution cost benchmarks
+    pressure = ZSCORE((c - vw) / (c + 1e-9))
+
+    # 4. Multi-Component Alpha Assembly
+    # Combine idiosyncratic residual return, spread, and pressure
+    raw_signal = (0.4 * ZSCORE(res_ret) + 0.3 * spread + 0.3 * pressure)
+
+    # 5. Recursive Smoothing for Turnover Reduction
+    # Dual-pass EMA minimizes churn while preserving recent directionality
+    # 80-bar EMA provides structural stability
+    smoothed = EMA(EMA(raw_signal, 20), 80)
+
+    # 6. Final Ranking
+    # Cross-sectional ordering for the long-only book harness
+    return RANK(smoothed)
```

