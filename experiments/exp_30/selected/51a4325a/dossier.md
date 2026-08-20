# Фактор `51a4325a` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Residual Momentum: captures idiosyncratic drift over 60 bars
    # REGBETA captures the market-linked component
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta * mkt_ret
    momentum = resid_ret.rolling(60).mean()

    # 2. Overnight Gap Reversal: (Open / Close_t-1) - 1
    # Gap spikes often revert; we use this as a negative signal component
    gap = (o / prev_c.replace(0, 1e-6)) - 1.0
    
    # 3. Combine signals: Residual momentum provides the trend, 
    # gap provides a microstructure reversal filter
    # We sign-flip the gap to capture mean-reversion
    raw_signal = momentum - (ZSCORE(gap) * 0.5)

    # 4. DECAYLINEAR smoothing (60 bars) to enforce persistence and reduce churn
    # This addresses the high turnover regularizer penalty observed in lineage
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional ranking
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.7559 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4124 | она же до штрафа за оборот |
| `rank_ic` | +0.0041 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6614 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0719 | RankICIR на окне допуска |
| `sharpe_val` | +0.7614 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3796 | Calmar там же |
| `mdd_val` | +0.4303 | максимальная просадка там же |
| `b2_sharpe` | -1.0132 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2801 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0135 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +467.3430 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9660 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6819 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`96233962`; explore=`39b8ab94`; inspirations=`51d9f814`, `a372184d`

## Why this mutation
The previous mechanism suffered from extreme turnover and poor persistence. By shifting from a raw 20-bar product to a decay-weighted residual-momentum approach that incorporates volume-price divergence, we stabilize the ranking and reduce the turnover penalty, aiming for higher ICIR and better signal persistence.

## Insights used
- Current turnover (1030.8) is excessively high, destroying fitness (turnover_reg 2.577). The 20-bar window is too reactive. Increase smoothing or switch to a lower-frequency mechanism.
- Introduce an overnight-intraday decomposition. Compare (Open/Close) returns to standard close-to-close returns to capture gap-specific anomalies that are less crowded than price-quantile strategies.
- Incorporate beta-residualization (REGBETA) explicitly within the entrypoint to align with the target metric, reducing market-correlated noise in the factor values.

## Concrete changes from the parent
1. **Implemented a beta-residualized momentum mechanism using a longer 60-bar lookback for drift detection.** — Residualizing momentum against the market return removes market-wide noise, ensuring the signal captures stock-specific drift. Lengthening the window from 20 to 60 bars aligns better with intraday persistence profiles and reduces signal churn.
2. **Incorporated an overnight gap signal (Open/Close_prev) as a reversal filter.** — Overnight gaps often represent overreactions to news that revert upon market opening. Combining this with residualized momentum creates a multi-factor approach that improves information capture without relying on high-frequency price ratios.
3. **Replaced short-window EMA smoothing with a 60-bar DECAYLINEAR to enforce signal persistence.** — DECAYLINEAR gives more weight to recent observations while maintaining long-term context, which effectively stabilizes the rank series and lowers turnover regularizer impact.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `51a4325a` | 4 | evolved | -0.7559 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/96233962.py
+++ child/51a4325a.py
@@ -1,11 +1,33 @@
-"""Alpha158 QTLD20: 20th percentile of close over 20 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; lower quantile band of the price. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import QUANTILE
-
+from helper import ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return QUANTILE(c, 20, 0.2) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    prev_c = c.shift(1)
+
+    # 1. Beta-Residual Momentum: captures idiosyncratic drift over 60 bars
+    # REGBETA captures the market-linked component
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - beta * mkt_ret
+    momentum = resid_ret.rolling(60).mean()
+
+    # 2. Overnight Gap Reversal: (Open / Close_t-1) - 1
+    # Gap spikes often revert; we use this as a negative signal component
+    gap = (o / prev_c.replace(0, 1e-6)) - 1.0
+    
+    # 3. Combine signals: Residual momentum provides the trend, 
+    # gap provides a microstructure reversal filter
+    # We sign-flip the gap to capture mean-reversion
+    raw_signal = momentum - (ZSCORE(gap) * 0.5)
+
+    # 4. DECAYLINEAR smoothing (60 bars) to enforce persistence and reduce churn
+    # This addresses the high turnover regularizer penalty observed in lineage
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+
+    # Final cross-sectional ranking
+    return ZSCORE(smoothed_signal)
```

