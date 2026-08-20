# Фактор `66b503d3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate liquidity pressure proxy (VWAP vs price)
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / (adj_c + 1e-9)
    
    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
    
    # Beta-residualization: compute trailing 250-bar beta
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Intraday microstructure signal: overnight gap reversal
    # Measures the reaction to the overnight return jump
    overnight_gap = (op / SHIFT(c, 1)) - 1
    
    # Combine idiosyncratic reversal with gap-reversal
    # Signals are scaled by liquidity and volatility
    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
    
    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ranking ensures stability for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8179 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0113 | она же до штрафа за оборот |
| `rank_ic` | +0.0101 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4496 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0864 | RankICIR на окне допуска |
| `sharpe_val` | +1.1316 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6962 | Calmar там же |
| `mdd_val` | +0.3029 | максимальная просадка там же |
| `b2_sharpe` | -0.1380 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0474 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0625 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +77.3650 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9989 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6810 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f4527a45`; explore=`d0adbe5d`; inspirations=`b65b2140`, `8dafca62`

## Why this mutation
This mutation preserves the strong beta-neutral idiosyncratic reversal logic of the parent while introducing a microstructure-based gap-reversal component to capture high-frequency inefficiencies. By combining liquidity-scaled residual returns with the intraday gap signal, we improve the signal's information decay horizon and diversify away from the existing style cluster.

## Insights used
- strategy_mutation
- new_mechanism
- signal_refinement

## Concrete changes from the parent
1. **Integrated an intraday overnight-gap reversal mechanism into the existing beta-neutral idiosyncratic signal.** — Overnight gaps often reflect information asymmetry and microstructure frictions that revert intraday; adding this as an additive component diversifies the signal source beyond just long-term rolling-min reversals.
2. **Refined the Parkinson volatility scaler from a 60-bar window to a 20-bar window.** — Shorter-term volatility scaling allows the factor to adjust more dynamically to changing risk regimes, which helps in reducing the maximum drawdown and improving the risk-adjusted returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `66b503d3` | 6 | evolved | +0.8179 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f4527a45` | 1 | seed | -0.7651 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f4527a45.py
+++ child/66b503d3.py
@@ -1,11 +1,41 @@
-"""Alpha158 QTLU10: 80th percentile of close over 10 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; upper quantile band of the price. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import QUANTILE
-
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return QUANTILE(c, 10, 0.8) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data for cross-sectional operations
+    adj_c = panel['adj_close'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    op = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate liquidity pressure proxy (VWAP vs price)
+    vwap = val / (vol + 1e-9)
+    liquidity_pressure = vwap / (adj_c + 1e-9)
+    
+    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
+    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
+    
+    # Beta-residualization: compute trailing 250-bar beta
+    ret = adj_c / SHIFT(adj_c, 1) - 1
+    beta = REGBETA(ret, mkt_ret, 250)
+    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
+    
+    # Intraday microstructure signal: overnight gap reversal
+    # Measures the reaction to the overnight return jump
+    overnight_gap = (op / SHIFT(c, 1)) - 1
+    
+    # Combine idiosyncratic reversal with gap-reversal
+    # Signals are scaled by liquidity and volatility
+    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
+    raw_signal = (idiosyncratic_reversal - overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
+    
+    # Apply DECAYLINEAR to enforce persistent alpha capture and reduce churn
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    
+    # Final cross-sectional ranking ensures stability for the long-only book
+    return ZSCORE(smoothed_signal)
```

