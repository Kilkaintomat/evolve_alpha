# Фактор `0f3cfc30` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Microstructure signal: VWAP divergence captures execution pressure and intraday friction
    # A positive spread suggests price is trading above average, indicating potential overextension or momentum
    spread = (c - vwap) / (vwap + 1.0e-8)
    
    # Macro-conditioning: Sensitivity to USDRUB to capture currency-linked risk factors
    beta_fx = REGBETA(spread, usdrub.diff(), 60)
    signal = spread - beta_fx * usdrub.diff()
    
    # Market neutralization: Ensure residual performance is prioritized
    beta_mkt = REGBETA(signal, mkt_ret, 60)
    neutral_signal = signal - beta_mkt.shift(1) * mkt_ret

    # Smoothing: Use DECAYLINEAR to stabilize signal and prioritize recent information
    # Decay window of 10 provides a balance between responsiveness and turnover reduction
    smoothed_signal = DECAYLINEAR(neutral_signal, 10)

    # Ranking: The final cross-sectional signal for relative performance assessment
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1331 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1110 | она же до штрафа за оборот |
| `rank_ic` | +0.0012 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7887 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1749 | RankICIR на окне допуска |
| `sharpe_val` | +0.5177 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5998 | Calmar там же |
| `mdd_val` | +0.4167 | максимальная просадка там же |
| `b2_sharpe` | +0.9118 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1489 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0552 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +97.6370 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8471 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9722 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f128b542`; explore=`558fb34b`; inspirations=`fcc75cf5`, `4a47e48d`

## Why this mutation
This model addresses high turnover and poor beta-neutral performance by incorporating VWAP-price divergence and macro-risk conditioning. By replacing triple-smoothed SMA with a decay-weighted liquidity-adjusted signal, we improve both responsiveness and stability.

## Insights used
- Introduce a macro-conditioned tilt using 'usdrub' or 'brent' changes.
- Incorporate VWAP-based price pressure (close vs VWAP) to capture intraday execution friction.
- Introduce DECAYLINEAR or EMA to smooth the ranking and improve path stability.

## Concrete changes from the parent
1. **Integration of VWAP-price divergence as a microstructure signal.** — VWAP divergence captures intraday liquidity imbalances better than raw volume rank, providing a structural alpha source that is less crowded than standard momentum.
2. **Macro-conditioning via USDRUB trend.** — Integrating exogenous FX context helps neutralize sector-level biases and improves the factor's alignment with market-wide risk regimes.
3. **Implementation of DECAYLINEAR for signal smoothing.** — Reduces turnover by dampening noise, shifting from high-frequency churn to a more stable, information-rich ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0f3cfc30` | 2 | evolved | -0.1331 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f128b542` | 1 | seed | +1.3677 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f128b542.py
+++ child/0f3cfc30.py
@@ -1,12 +1,31 @@
-"""GTJA #173: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import LOG
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import DECAYLINEAR, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return 3 * SMA_CN(c, 13, 2) - 2 * SMA_CN(SMA_CN(c, 13, 2), 13, 2) + SMA_CN(SMA_CN(SMA_CN(LOG(c), 13, 2), 13, 2), 13, 2)+    # Extract panel data
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # Microstructure signal: VWAP divergence captures execution pressure and intraday friction
+    # A positive spread suggests price is trading above average, indicating potential overextension or momentum
+    spread = (c - vwap) / (vwap + 1.0e-8)
+    
+    # Macro-conditioning: Sensitivity to USDRUB to capture currency-linked risk factors
+    beta_fx = REGBETA(spread, usdrub.diff(), 60)
+    signal = spread - beta_fx * usdrub.diff()
+    
+    # Market neutralization: Ensure residual performance is prioritized
+    beta_mkt = REGBETA(signal, mkt_ret, 60)
+    neutral_signal = signal - beta_mkt.shift(1) * mkt_ret
+
+    # Smoothing: Use DECAYLINEAR to stabilize signal and prioritize recent information
+    # Decay window of 10 provides a balance between responsiveness and turnover reduction
+    smoothed_signal = DECAYLINEAR(neutral_signal, 10)
+
+    # Ranking: The final cross-sectional signal for relative performance assessment
+    return RANK(smoothed_signal)
```

