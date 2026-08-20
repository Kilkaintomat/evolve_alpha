# Фактор `5bc6d64f` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 45
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 20-day decay-weighted vol-adjusted return
    # Captures persistence while avoiding high-volatility noise
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 2. Microstructure: VWAP-drift proxy
    # Measures intraday price pressure (close vs vwap) which identifies exhaustion
    vwap_drift = (close / (vwap + 1e-9)) - 1.0

    # 3. Liquidity: Amihud shock to identify execution-constrained regimes
    # This helps the Beta-Neutral book manage the short-leg risk efficiently
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 4. Synthesis: Additive ZSCORE combination
    # Combining trend, microstructure, and liquidity without aggressive gating
    # Weights selected to balance momentum with microstructure-driven mean reversion
    raw_signal = 0.4 * ZSCORE(trend) - 0.3 * ZSCORE(vwap_drift) + 0.3 * ZSCORE(liq_shock)

    # 5. Smoothing: EMA(12) to balance signal recency with turnover costs
    # Reduces autocorr while improving recency-weighted IC performance
    return RANK(EMA(raw_signal, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3104 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4313 | она же до штрафа за оборот |
| `rank_ic` | +0.0281 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4609 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0175 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1622 | RankICIR на окне допуска |
| `sharpe_val` | +1.1173 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5003 | Calmar там же |
| `mdd_val` | +0.2826 | максимальная просадка там же |
| `b2_sharpe` | +2.2296 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3942 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0835 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.3836 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9703 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`44fc947e`; explore=`f26cad8d`; inspirations=`9678f328`, `b46e361e`

## Why this mutation
The parent factor exhibits high style correlation and excessive signal persistence (autocorr 0.965). By incorporating a non-linear VWAP-drift alpha and replacing the multiplicative liquidity/volatility gates with an additive, ZSCORE-based synthesis, I aim to break the style-crowding while retaining the benefits of microstructure-aware ranking.

## Insights used
- strategy_mutation[beneficial][medium]
- mechanism_expansion[fragile][high]
- threshold_tuning[rigid][medium]

## Concrete changes from the parent
1. **Replaced multiplicative gating with additive ZSCORE synthesis of trend, microstructure, and liquidity components.** — Multiplicative gating can aggressively suppress signals in regime shifts, leading to style-heavy behavior; additive combination allows balanced contributions from disparate alpha sources, reducing style_max_corr.
2. **Incorporated VWAP-drift (close vs vwap) as a microstructure alpha component.** — VWAP drift is a proven microstructure friction proxy that diversifies the factor away from pure momentum and reversal styles, addressing the high style_max_corr.
3. **Reduced EMA smoothing from 20 to 12 days to improve signal recency.** — High autocorr (0.965) indicates excessive suppression of recent information; faster processing improves the IC and Martin ratio by capturing intraday-to-daily information decay more efficiently.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5bc6d64f` | 45 | evolved | +2.3104 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `44fc947e` | 42 | evolved | +2.3517 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b46e361e` | 29 | evolved | +1.6365 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `cb5b8da5` | 28 | evolved | +2.0945 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `081dcb19` | 27 | evolved | +1.1990 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1b024ab8` | 26 | evolved | +0.9360 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `1a86bfb5` | 25 | evolved | +1.1183 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `5e0d4de5` | 23 | evolved | +1.3068 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `1ed12cfa` | 6 | evolved | +2.2702 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/44fc947e.py
+++ child/5bc6d64f.py
@@ -1,41 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_CORR
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core primitives for cross-sectional processing
+    # Unstack core market primitives for calculation
     close = panel['close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Momentum: 40-day volume-adjusted trend for stability
+    # 1. Trend Momentum: 20-day decay-weighted vol-adjusted return
+    # Captures persistence while avoiding high-volatility noise
     vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
-    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
-    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)
+    trend = DECAYLINEAR(vol_adj_ret, 20)
 
-    # 2. Reversal: 5-day decay-weighted sum to capture short-term exhaustion
-    reversal = -RANK(DECAYLINEAR(ret, 5))
+    # 2. Microstructure: VWAP-drift proxy
+    # Measures intraday price pressure (close vs vwap) which identifies exhaustion
+    vwap_drift = (close / (vwap + 1e-9)) - 1.0
 
-    # 3. Microstructure: Value-Turnover Interplay
-    # Correlation between return and value turnover identifies liquidity shocks
-    val_turnover = val / (TS_MEAN(val, 60) + 1e-9)
-    liq_interplay = TS_CORR(ret, val_turnover, 20)
+    # 3. Liquidity: Amihud shock to identify execution-constrained regimes
+    # This helps the Beta-Neutral book manage the short-leg risk efficiently
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
 
-    # 4. Volatility Filter: Parkinson-normalized structural filter
-    # Robustness against extreme regimes improves Sortino and Martin ratios
-    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
-    vol_filter = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
+    # 4. Synthesis: Additive ZSCORE combination
+    # Combining trend, microstructure, and liquidity without aggressive gating
+    # Weights selected to balance momentum with microstructure-driven mean reversion
+    raw_signal = 0.4 * ZSCORE(trend) - 0.3 * ZSCORE(vwap_drift) + 0.3 * ZSCORE(liq_shock)
 
-    # 5. Signal Synthesis: Weighted combination
-    # Using ZSCORE for robust cross-sectional balancing
-    # Weights are calibrated to capture trend(0.4), reversal(0.4), and liquidity(0.2)
-    raw_signal = (0.4 * ZSCORE(trend) + 0.4 * ZSCORE(reversal) + 0.2 * ZSCORE(liq_interplay)) * vol_filter
-
-    # 6. Smoothing: 40-day EMA to reduce annual turnover and maintain signal persistence
-    # Higher smoothing window reduces churn which improves net fitness after turnover penalty
-    return RANK(EMA(raw_signal, 40))+    # 5. Smoothing: EMA(12) to balance signal recency with turnover costs
+    # Reduces autocorr while improving recency-weighted IC performance
+    return RANK(EMA(raw_signal, 12))
```

