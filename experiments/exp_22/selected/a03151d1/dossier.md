# Фактор `a03151d1` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting base inputs for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Parkinson vol for robust idiosyncratic risk normalization
    # Parkinson captures intraday range effectively as a proxy for volatility
    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)

    # 2. Risk-adjusted Momentum component
    # Normalize return velocity by volatility to focus on consistent trend quality
    ret = (c / c.shift(1)) - 1.0
    mom = (c / c.shift(21) - 1.0)
    risk_adj_mom = mom / (TS_STD(ret, 20).replace(0, np.nan) + 1e-9)
    trend_quality = RANK(risk_adj_mom) / (vol_dampener + 1e-9)

    # 3. Sentiment: Separate overnight gaps from intraday reversal to capture microstructure
    gap = RANK((o / prev_c) - 1.0)
    intraday_rev = -RANK((c / o) - 1.0)

    # 4. Volume conviction: EMA-smoothed log volume ratio
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 5. Composite Signal: Combined factors with rank-based constraints
    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)

    # 6. Final smoothing: Increased decay window to 45 to reduce churn and turnover costs
    # Use a longer window to ensure signal alpha persists beyond the t+1->t+2 trade execution
    return RANK(DECAYLINEAR(raw_signal, 45))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9582 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0242 | она же до штрафа за оборот |
| `rank_ic` | +0.0302 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3951 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0025 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2880 | RankICIR на окне допуска |
| `sharpe_val` | +1.2551 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8928 | Calmar там же |
| `mdd_val` | +0.2183 | максимальная просадка там же |
| `b2_sharpe` | +1.4043 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2110 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0807 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +26.3822 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9913 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9880 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`4d17db06`; explore=`54bf0de9`; inspirations=`bb5947ca`, `d494d245`

## Why this mutation
Increased the DECAYLINEAR smoothing window to 45 days to reduce signal turnover and address the high turnover regularizer penalty. Introduced risk-adjusted momentum by normalizing with TS_STD, enhancing the signal's focus on trend quality and lowering tail risk as indicated by the martin_recency insights.

## Insights used
- The signal turnover (75.8) is high relative to the rank autocorrelation (0.925). The DECAYLINEAR(8) window is too short, causing high transaction costs. Increase decay window to 20-30 to stabilize.
- Low Martin ratio (-3.78) and high MDD (0.46) indicate high tail risk. Replace the raw RANK(mom) with a risk-adjusted momentum (e.g., momentum / TS_STD(ret, 20)) to emphasize trend quality over pure price velocity.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 8 to 45 bars to improve signal persistence and reduce transaction costs.** — High signal turnover leads to large regularizer penalties; an increased window acts as a low-pass filter to favor more stable, longer-horizon trends.
2. **Normalized momentum component by dividing by the 20-day trailing standard deviation of returns.** — Risk-adjusting momentum highlights high-quality trends while penalizing volatile, unreliable price movements, thereby improving tail-risk performance metrics like the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4d17db06.py
+++ child/a03151d1.py
@@ -1,11 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, DECAYLINEAR
+from helper import RANK, EMA, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
-    # c: close, o: open, h: high, l: low, v: volume
+    # Extracting base inputs for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -13,28 +12,29 @@
     v = panel['volume'].unstack('secid')
     prev_c = c.shift(1)
 
-    # 1. Trend Quality: Reduced lookback to 21 days (from 126) for faster regime capture
-    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    # 1. Parkinson vol for robust idiosyncratic risk normalization
+    # Parkinson captures intraday range effectively as a proxy for volatility
+    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
     vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
-    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
-    trend_quality = RANK(mom) / (vol_dampener + 1e-9)
 
-    # 2. Sentiment: Split into overnight gap and intraday reversal to capture microstructure friction
-    # Overnight: (Open/PrevClose) - 1. Intraday: (Close/Open) - 1. Negatively rank intraday for reversal.
+    # 2. Risk-adjusted Momentum component
+    # Normalize return velocity by volatility to focus on consistent trend quality
+    ret = (c / c.shift(1)) - 1.0
+    mom = (c / c.shift(21) - 1.0)
+    risk_adj_mom = mom / (TS_STD(ret, 20).replace(0, np.nan) + 1e-9)
+    trend_quality = RANK(risk_adj_mom) / (vol_dampener + 1e-9)
+
+    # 3. Sentiment: Separate overnight gaps from intraday reversal to capture microstructure
     gap = RANK((o / prev_c) - 1.0)
     intraday_rev = -RANK((c / o) - 1.0)
 
-    # 3. Liquidity/Volume conviction:
-    # Using EMA volatility of log-volume to dampen signal churn.
+    # 4. Volume conviction: EMA-smoothed log volume ratio
     log_vol = np.log1p(v)
     rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
 
-    # 4. Composite Signal:
-    # Combination of trend, sentiment components, and volume conviction.
-    # Using RANK ensures bounded distribution for additive interaction.
+    # 5. Composite Signal: Combined factors with rank-based constraints
     raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)
 
-    # 5. Final smoothing: Reduced window from 20 to 8 to improve responsiveness
-    # DECAYLINEAR enforces signal persistence while minimizing churn.
-    return RANK(DECAYLINEAR(raw_signal, 8))+    # 6. Final smoothing: Increased decay window to 45 to reduce churn and turnover costs
+    # Use a longer window to ensure signal alpha persists beyond the t+1->t+2 trade execution
+    return RANK(DECAYLINEAR(raw_signal, 45))
```

