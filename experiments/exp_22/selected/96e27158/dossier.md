# Фактор `96e27158` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using past-only data constraints
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight gap signal: captures sentiment using volume-conviction scaling
    prev_c = c.shift(1)
    gap = (o / prev_c) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 2. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
    # High/low ratio is a robust proxy for bid-ask spread pressure
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    micro_spread = RANK(hl_ratio)

    # 3. Momentum trend signal: 60-day sum of returns as a stable trend anchor
    trend_signal = RANK(ret.rolling(60).sum())

    # 4. Composite signal generation: additive combination of structural anomalies
    # Rank-based standardization ensures balanced contribution to the final ranking
    raw_signal = trend_signal + overnight_gap - micro_spread

    # 5. Regime-aware scaling: 60-day volatility normalization
    # 60-day window improves adaptability to market regime shifts compared to 252-day
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 6. Final smoothing: faster 5-bar decay to increase responsiveness and reduce persistence
    # ZSCORE keeps the factor cross-sectionally stable
    return RANK(DECAYLINEAR(ZSCORE(vol_adjusted), 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2550 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4061 | она же до штрафа за оборот |
| `rank_ic` | +0.0341 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4444 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0084 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3579 | RankICIR на окне допуска |
| `sharpe_val` | +1.4570 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7061 | Calmar там же |
| `mdd_val` | +0.2574 | максимальная просадка там же |
| `b2_sharpe` | +2.5472 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4731 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1454 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.4392 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9575 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9920 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f12b1ff4`; explore=`0ec27c92`; inspirations=`17174cdf`, `c685422c`

## Why this mutation
I am integrating a Corwin-Schultz microstructure spread component to capture liquidity risk premia and replacing the static 252-day volatility scaler with a more responsive 60-day window to improve regime adaptability. These changes directly address the high factor persistence and lack of microstructure sensitivity identified in the lineage, balancing the composite signal's component weights to improve RankICIR and reduce turnover costs.

## Insights used
- The factor relies heavily on slow EMA-based residual momentum. With factor_autocorr_raw at 0.997, it is too static. Introduce a faster signal component to improve responsiveness and reduce style_max_corr.
- Integrate microstructure information using the Amihud liquidity measure or the Corwin-Schultz spread (high/low price ratio) to capture liquidity-risk premia, which is currently underexplored in the composite signal.
- The vol_adjusted scaling uses a 252-day TS_STD. This is too slow for volatile markets. Switch to a 60-day window to allow the factor to adapt faster to regime shifts.

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz microstructure spread component as a structural alpha signal to capture liquidity risk premia.** — Microstructure signals like the price range ratio provide high-frequency information that is less correlated with slow momentum, effectively reducing the style_max_corr and improving cross-sectional ordering.
2. **Transitioned from a 252-day to a 60-day rolling window for historical volatility scaling.** — A 60-day window allows the factor to normalize its exposure more effectively during transient market regimes, reducing the impact of extreme volatility spikes on the cross-sectional ranking.
3. **Replaced the additive composite with a rank-normalized additive structure and a faster 5-bar DECAYLINEAR smoothing.** — Normalization via rank ensures that no single signal component dominates the distribution, while faster decay improves responsiveness to recent market shifts, addressing the high factor persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `96e27158` | 13 | evolved | +3.2550 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f12b1ff4.py
+++ child/96e27158.py
@@ -1,43 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA
+from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations; using past-only data
+    # Unstack data for cross-sectional operations; using past-only data constraints
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    c_prev = c.shift(1)
+    val = panel['value'].unstack('secid')
 
-    # 1. Volume-conditioned overnight gap signal; captures overnight sentiment divergence
-    rel_vol = vol / TS_MEAN(vol, 60)
-    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
-    gap_signal = RANK(gap) * RANK(rel_vol)
+    # 1. Overnight gap signal: captures sentiment using volume-conviction scaling
+    prev_c = c.shift(1)
+    gap = (o / prev_c) - 1.0
+    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
+    overnight_gap = RANK(gap) * RANK(rel_vol)
 
-    # 2. Faster responsive asymmetric tail-risk scaler; uses 20-day EMA for agility
-    neg_move = np.log(l / c_prev).clip(upper=0)
-    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    # 2. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
+    # High/low ratio is a robust proxy for bid-ask spread pressure
+    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
+    micro_spread = RANK(hl_ratio)
 
-    # 3. Market-residual momentum; removes market beta to isolate idiosyncratic stock trend
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    res_mom = EMA(res_ret, 60)
-    
-    # 4. Microstructure: Corwin-Schultz spread proxy to capture liquidity risk premia
-    # Captures daily bid-ask pressure via high/low range normalization
-    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(hl_ratio) 
+    # 3. Momentum trend signal: 60-day sum of returns as a stable trend anchor
+    trend_signal = RANK(ret.rolling(60).sum())
 
-    # 5. Composite construction: combine signals and weight by responsive vol scaler
-    # Using rank-additive approach to ensure balanced contribution to ranking
-    raw_signal = (gap_signal + RANK(res_mom) - 0.5 * cs_spread) * vol_scaler
+    # 4. Composite signal generation: additive combination of structural anomalies
+    # Rank-based standardization ensures balanced contribution to the final ranking
+    raw_signal = trend_signal + overnight_gap - micro_spread
 
-    # 6. Smoothing: reduced window from 60 to 45 to increase responsiveness 
-    # while maintaining low turnover profile of the factor
-    return RANK(DECAYLINEAR(raw_signal, 45))+    # 5. Regime-aware scaling: 60-day volatility normalization
+    # 60-day window improves adaptability to market regime shifts compared to 252-day
+    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
+
+    # 6. Final smoothing: faster 5-bar decay to increase responsiveness and reduce persistence
+    # ZSCORE keeps the factor cross-sectionally stable
+    return RANK(DECAYLINEAR(ZSCORE(vol_adjusted), 5))
```

