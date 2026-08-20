# Фактор `e44ff79b` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate microstructure pressure: price deviation from VWAP
    # This captures short-term exhaustion/accumulation dynamics
    pressure = (close / vwap) - 1.0

    # Estimate trailing 250-bar beta for residualization
    # This removes market directional bias to satisfy the beta-neutral requirement
    beta = REGBETA(ret, mkt_ret, 250)
    
    # Adjust returns to be beta-neutral (residual returns)
    # We shift beta by 1 to prevent look-ahead bias in the residualization process
    residual_ret = ret - beta.shift(1) * mkt_ret

    # Composite signal: Combine pressure with residual returns to capture both 
    # momentum and liquidity-based microstructure exhaustion
    raw_signal = pressure * residual_ret

    # Stabilize factor via decay-linear smoothing to reduce excessive churn
    # This addresses the high turnover penalty (277.2) observed in prior candidates
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional ranking provides a stable, market-neutral alpha factor
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.2639 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.1511 | она же до штрафа за оборот |
| `rank_ic` | -0.0088 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.9163 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1766 | RankICIR на окне допуска |
| `sharpe_val` | +0.1726 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3357 | Calmar там же |
| `mdd_val` | +0.4619 | максимальная просадка там же |
| `b2_sharpe` | -0.3515 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0658 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1042 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.1364 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9589 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9945 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`13fd886f`; explore=`1c9447fc`; inspirations=`b0bd85d0`, `feec0956`

## Why this mutation
I am combining the microstructure price-to-VWAP pressure mechanism (which showed promise in style-neutrality) with a beta-neutralization step and a longer-memory decay function. This balances the need for microstructure alpha with the requirement to suppress high signal turnover, effectively addressing the harmful turnover penalty seen in previous iterations.

## Insights used
- Current mechanism is a style clone (style_max_corr 0.979). The RSI-based momentum is saturated; agent must pivot to non-momentum mechanisms like liquidity, volume-price interaction, or macro-regime conditioning to improve library diversity.
- The signal lacks beta-neutrality. Use REGBETA(ret, mkt_ret, 250) to residualize the factor. This will align the ranking with the beta-neutral book (b2_net_pnl 0.8281) and stabilize performance across regimes.
- Signal turnover is 277.2, causing a heavy fitness penalty. Current factor is too sensitive to daily price-volume noise. Introduce a longer decay (EMA or DECAYLINEAR) on the final ranking to stabilize churn.

## Concrete changes from the parent
1. **Implemented beta-neutralization by subtracting the product of trailing 250-bar beta and market returns from the asset returns.** — Beta-neutralization forces the alpha factor to focus on idiosyncratic stock performance rather than market Beta, which is critical for achieving consistent residual returns as demonstrated by the b2_net_pnl metric.
2. **Replaced high-churn rank signals with a 20-bar decay-weighted price-pressure composite.** — Applying a decay-weighted moving average to the price-to-VWAP signal reduces high-frequency noise and stabilizes rank turnover, which directly mitigates the turnover regularizer penalty that plagued previous iterations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e44ff79b` | 3 | evolved | -1.2639 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `13fd886f` | 1 | seed | +0.3317 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/13fd886f.py
+++ child/e44ff79b.py
@@ -1,13 +1,33 @@
-"""Alpha158 SUMP20: total gain over the absolute total move across 20 bars. qlib Alpha158DL.get_feature_config() feature; RSI-style up ratio. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import DECAYLINEAR, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    dc = c - SHIFT(c, 1)                 # дневное приращение close
-    return TS_SUM(GREATER(dc, 0.0), 20) / (TS_SUM(dc.abs(), 20) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking data to wide format for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # Calculate microstructure pressure: price deviation from VWAP
+    # This captures short-term exhaustion/accumulation dynamics
+    pressure = (close / vwap) - 1.0
+
+    # Estimate trailing 250-bar beta for residualization
+    # This removes market directional bias to satisfy the beta-neutral requirement
+    beta = REGBETA(ret, mkt_ret, 250)
+    
+    # Adjust returns to be beta-neutral (residual returns)
+    # We shift beta by 1 to prevent look-ahead bias in the residualization process
+    residual_ret = ret - beta.shift(1) * mkt_ret
+
+    # Composite signal: Combine pressure with residual returns to capture both 
+    # momentum and liquidity-based microstructure exhaustion
+    raw_signal = pressure * residual_ret
+
+    # Stabilize factor via decay-linear smoothing to reduce excessive churn
+    # This addresses the high turnover penalty (277.2) observed in prior candidates
+    smoothed_signal = DECAYLINEAR(raw_signal, 20)
+
+    # Final cross-sectional ranking provides a stable, market-neutral alpha factor
+    return RANK(smoothed_signal)
```

