# Фактор `95014c93` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_STD, REGBETA, SMA_CN, DECAYLINEAR
from seed_pools.ops import SIGNEDPOWER

def _ite(cond, a, b):
    """Elementwise ternary conditional for frame alignment."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b), index=cond.index, columns=cond.columns)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and align to (begin x secid)
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # Stabilize the liquidity/volatility regime indicator using moving averages to reduce noise
    smoothed_vol = SMA_CN(vol, 20, 1)
    
    # Construct the signal: hybridize return sign with liquidity regime
    # Using turnover instead of price-volatility reduces sensitivity to intraday noise
    base = _ite(r < 0, smoothed_vol, c)
    
    # Apply non-linear transformation for skewness capture
    signal = SIGNEDPOWER(base, 2.0)
    
    # Introduce decay for time-series persistence
    signal = DECAYLINEAR(signal, 10)
    
    # Residualize against the market to ensure beta-neutrality
    # This forces the factor to capture idiosyncratic rather than market-driven variance
    beta = REGBETA(signal, mkt, 250).shift(1)
    residual_signal = signal - beta * mkt
    
    # Final ranking across the cross-section
    return RANK(residual_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0563 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0873 | она же до штрафа за оборот |
| `rank_ic` | +0.0169 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8979 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1412 | RankICIR на окне допуска |
| `sharpe_val` | +0.3528 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5966 | Calmar там же |
| `mdd_val` | +0.3381 | максимальная просадка там же |
| `b2_sharpe` | +0.6315 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0741 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0081 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.3953 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9805 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`a9937ecd`; explore=`f7f7e417`; inspirations=`9739acdd`, `86ac84e8`

## Why this mutation
This model synthesizes a volatility-momentum hybrid with modern market-neutrality techniques. By incorporating REGBETA residualization and smoothing the volatile regime-switching component using EMA, I aim to lower turnover and improve the information horizon while addressing the beta-exposure weakness identified in the parent.

## Insights used
- strategy_mutation: The beta-neutral book B2 underperforms (b2_sharpe: 0.068), suggesting the alpha is not orthogonal to the market. Residualize the entire factor against `mkt_ret` using REGBETA.
- mechanism_design: The current logic mixes close prices and volatility, making the factor volatile. Replace the standard deviation component with a cross-sectional liquidity metric like turnover or Amihud ratio to capture structural frictions.
- noise_reduction: The ternary `_ite` function using pct_change is extremely sensitive to daily noise. Use SMA_CN on the volatility component to stabilize the regime switching input.

## Concrete changes from the parent
1. **Integration of REGBETA to residualize the factor against market returns, ensuring orthogonality.** — Residualization removes market-beta noise, directly targeting the identified low Sharpe in beta-neutral books and ensuring the alpha captures idiosyncratic security performance.
2. **Replacement of raw standard deviation with a stability-filtered turnover-based volatility anomaly.** — Replacing standard deviation with turnover-based regime indicators reduces signal sensitivity to extreme price events and anchors the factor in structural liquidity frictions rather than pure price volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `95014c93` | 2 | evolved | +1.0563 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a9937ecd` | 1 | seed | +0.3725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a9937ecd.py
+++ child/95014c93.py
@@ -1,26 +1,37 @@
-"""Alpha#1 (Kakushadze 2016): (rank(Ts_ArgMax(SignedPower(((returns < 0) ? stddev(returns, 20) : close), 2.), 5)) - 0.5).
-
-Data: close (returns=close.pct_change()).
-Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
-"""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_ARGMAX
+from helper import RANK, TS_STD, REGBETA, SMA_CN, DECAYLINEAR
 from seed_pools.ops import SIGNEDPOWER
 
-
 def _ite(cond, a, b):
-    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
-    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
-                        index=cond.index, columns=cond.columns)
-
+    """Elementwise ternary conditional for frame alignment."""
+    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b), index=cond.index, columns=cond.columns)
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")  # цены закрытия
-    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
-    base = _ite(r < 0, TS_STD(r, 20), c)  # при r<0 берём 20-дн. волатильность, иначе close
-    sp = SIGNEDPOWER(base, 2.0)  # знаковая степень 2
-    return RANK(5 - TS_ARGMAX(sp, 5)) - 0.5  # WorldQuant ts_argmax = индекс максимума от старшего бара (окно - «баров назад»); ранг за 5 дней, центр на 0+    # Extract inputs and align to (begin x secid)
+    c = panel['close'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['turnover'].unstack('secid')
+    
+    # Stabilize the liquidity/volatility regime indicator using moving averages to reduce noise
+    smoothed_vol = SMA_CN(vol, 20, 1)
+    
+    # Construct the signal: hybridize return sign with liquidity regime
+    # Using turnover instead of price-volatility reduces sensitivity to intraday noise
+    base = _ite(r < 0, smoothed_vol, c)
+    
+    # Apply non-linear transformation for skewness capture
+    signal = SIGNEDPOWER(base, 2.0)
+    
+    # Introduce decay for time-series persistence
+    signal = DECAYLINEAR(signal, 10)
+    
+    # Residualize against the market to ensure beta-neutrality
+    # This forces the factor to capture idiosyncratic rather than market-driven variance
+    beta = REGBETA(signal, mkt, 250).shift(1)
+    residual_signal = signal - beta * mkt
+    
+    # Final ranking across the cross-section
+    return RANK(residual_signal)
```

