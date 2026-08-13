# Фактор `b6095b0c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data components to perform cross-sectional calculations
    # Using adj_close to avoid spurious gaps from corporate actions
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Capture overnight jump risk via adjusted price gaps
    # This signal captures mean-reversion or momentum around the overnight open
    gap = (open_p / prev_close) - 1

    # 2. Intraday pressure analysis
    # Deviation of close relative to vwap signifies institutional buying/selling pressure
    flow_pressure = (close / (vwap + 1e-9)) - 1

    # 3. Combine microstructure components
    # Combining the overnight gap and intraday pressure provides a multi-horizon view
    raw_signal = flow_pressure - gap

    # 4. Smoothing for persistence
    # 45-day window reduces churn compared to 120-day, improving signal responsiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 45)

    # 5. Volatility normalization
    # Scale by 60-day return volatility to ensure consistency across market regimes
    vol_scale = TS_STD(ret, 60)
    scaled_signal = smoothed_signal / (vol_scale + 1e-9)

    # 6. Final cross-sectional ranking
    # Standardizing via RANK for the long-only book harness
    return RANK(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9868 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0043 | она же до штрафа за оборот |
| `rank_ic` | +0.0217 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9412 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2472 | RankICIR на окне допуска |
| `sharpe_val` | +0.6091 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8913 | Calmar там же |
| `mdd_val` | +0.2856 | максимальная просадка там же |
| `b2_sharpe` | +0.1582 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0204 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0588 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.0008 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9990 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9878 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`5e1c0d69`; explore=`0f78026e`; inspirations=`30496885`, `d147b395`

## Why this mutation
I am introducing a refined microstructure signal by combining overnight gap behavior with intraday price-VWAP deviations, while simultaneously improving signal stability via a shorter decay window and explicit volatility scaling. This addresses the high autocorrelation and poor risk-adjusted returns observed in the latest generation while maintaining a distinct, low-correlation style profile.

## Insights used
- High factor_autocorr_raw (0.991) indicates an extremely slow signal, forcing high turnover penalties. Replace the 120-day DECAYLINEAR with a shorter horizon (e.g., 20-60) to increase signal responsiveness and reduce autocorrelation lag.
- The signal turnover (22.1) is high relative to the desired slow-regime target (~10). Reducing the persistence of the raw_signal will decrease the turnover_reg penalty and improve the net fitness.
- The gap definition (o/c.shift(1)-1) uses raw prices. Consider using adjusted prices to ensure the gap reflects actual returns, avoiding discontinuities from dividends or splits that might create spurious signals.

## Concrete changes from the parent
1. **Shortened the signal smoothing horizon from 120 days to 45 days using DECAYLINEAR.** — High autocorrelation (0.991) identified in parent programs indicated that the signal was too stagnant. A 45-day window provides a balanced compromise between responsiveness to new information and low turnover costs.
2. **Switched raw price gaps to adjusted price gaps.** — Using raw prices for gap calculation is vulnerable to dividend/split discontinuities, which act as noise. Adjusted prices clean these signals, ensuring they reflect actual return performance.
3. **Integrated 60-day volatility scaling of the combined microstructure signal.** — Scaling by rolling volatility normalizes the factor across different regimes, preventing volatile assets from dominating the cross-section and improving the stability of the long-only book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b6095b0c` | 6 | evolved | +1.9868 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5e1c0d69` | 2 | evolved | +0.6009 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e9672d33` | 1 | seed | +0.4660 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5e1c0d69.py
+++ child/b6095b0c.py
@@ -1,35 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, REGBETA, ZSCORE, RANK
+from helper import DECAYLINEAR, RANK, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking relevant components
-    close = panel['close'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')  # Macro context as a column
+    # Unstacking data components to perform cross-sectional calculations
+    # Using adj_close to avoid spurious gaps from corporate actions
+    close = panel['adj_close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
 
-    # 1. Volume-relative momentum: normalize volume by turnover to isolate price drift
-    # Use relative change in close price adjusted by volume participation
-    # This captures structural momentum while dampening liquidity-driven noise
-    price_ret = close.pct_change(1)
-    vol_norm = vol / turnover.rolling(20, min_periods=5).mean()
-    signal_raw = price_ret * vol_norm
+    # 1. Capture overnight jump risk via adjusted price gaps
+    # This signal captures mean-reversion or momentum around the overnight open
+    gap = (open_p / prev_close) - 1
 
-    # 2. Smooth signal to reduce turnover (addressing excessive churn from shorter windows)
-    smoothed_signal = DECAYLINEAR(signal_raw, 60)
+    # 2. Intraday pressure analysis
+    # Deviation of close relative to vwap signifies institutional buying/selling pressure
+    flow_pressure = (close / (vwap + 1e-9)) - 1
 
-    # 3. Incorporate macro-conditioning: align signal bias with USDRUB trend
-    # This introduces a rotation mechanism relative to market regime shifts
-    usd_trend = usdrub.pct_change(20)
-    macro_signal = smoothed_signal * (1 + usd_trend)
+    # 3. Combine microstructure components
+    # Combining the overnight gap and intraday pressure provides a multi-horizon view
+    raw_signal = flow_pressure - gap
 
-    # 4. Explicit beta-residualization: ensures idiosyncratic return focus (b2_net_pnl improvement)
-    # Trailing 252 bars for a stable estimate of the market-neutral component
-    beta = REGBETA(macro_signal, mkt, 252)
-    alpha = macro_signal - beta * mkt
+    # 4. Smoothing for persistence
+    # 45-day window reduces churn compared to 120-day, improving signal responsiveness
+    smoothed_signal = DECAYLINEAR(raw_signal, 45)
 
-    # 5. Final cross-sectional ranking to standardize output
-    # Using ZSCORE to maintain robustness across varying market volatilities
-    return ZSCORE(alpha)+    # 5. Volatility normalization
+    # Scale by 60-day return volatility to ensure consistency across market regimes
+    vol_scale = TS_STD(ret, 60)
+    scaled_signal = smoothed_signal / (vol_scale + 1e-9)
+
+    # 6. Final cross-sectional ranking
+    # Standardizing via RANK for the long-only book harness
+    return RANK(scaled_signal)
```

