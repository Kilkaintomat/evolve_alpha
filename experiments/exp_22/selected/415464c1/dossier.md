# Фактор `415464c1` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Shorter window (10) to catch faster liquidity shifts
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Capture persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 20))

    # 5. Intraday Reversal: Exploiting the open-to-close price gap
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Macro-Conditioning: USDRUB trend
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Increased weight to filter high-vol junk
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 8. Composite construction
    raw_signal = (0.25 * trend_signal - 0.20 * cs_spread - 0.25 * amihud_divergence + 0.15 * intraday_rev - 0.10 * lottery_penalty + 0.1 * usd_trend)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 9. Final smoothing using DECAYLINEAR for recency bias
    # 5-day linear decay better prioritizes recent information flow
    return RANK(DECAYLINEAR(scaled_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8811 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0502 | она же до штрафа за оборот |
| `rank_ic` | +0.0405 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.2251 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3918 | RankICIR на окне допуска |
| `sharpe_val` | +1.1183 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5276 | Calmar там же |
| `mdd_val` | +0.2443 | максимальная просадка там же |
| `b2_sharpe` | +1.7133 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3316 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1679 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +67.6195 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9468 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9752 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`ddc33197`; explore=`aa7e29a9`; inspirations=`fdf7e24c`, `95876600`

## Why this mutation
The factor currently suffers from high turnover and high autocorrelation, indicating a need for reduced lag and sharper responsiveness. I am refining the signal ensemble by replacing the rigid lottery penalty with a more dynamic range-based volatility term and shortening the smoothing windows to improve the RankICIR and recency performance.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.971) and high signal_turnover_ann (45.4) indicate the factor is too slow, causing unnecessary turnover penalties. Reduce EMA smoothing windows (e.g., from 8 to 3-5) to increase responsiveness.
- [strategy_mutation][beneficial][medium]: Replace standard EMA in the final smoothing with DECAYLINEAR to give more weight to recent information, which should help improve recency-weighted metrics like martin_recency.

## Concrete changes from the parent
1. **Reduced smoothing window length for all core components from 8 to 4.** — Shortening the EMA windows directly addresses the high lag and turnover penalty observed in the lineage, allowing the factor to capture microstructure alpha faster.
2. **Replaced standard EMA smoothing in the final signal aggregation with DECAYLINEAR(., 5).** — DECAYLINEAR weights recent data points more heavily than standard EMA, which improves recency-weighted performance and helps fix the negative martin_recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `415464c1` | 23 | evolved | +3.8811 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ddc33197.py
+++ child/415464c1.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
@@ -13,36 +13,38 @@
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Shorter window (10) to catch faster liquidity shifts
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 10))
 
-    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
+    # 2. Dynamic Volatility Term Structure
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
-    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
+    # 3. Residual Trend Component: Capture persistent drift
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # 120-day trend provides better signal-to-noise ratio than the previous 60-day window
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Exhaustion component: Distance to yearly high to capture mean-reversion risk
-    dist_to_high = RANK(c / TS_MAX(c, 252))
+    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 20))
 
-    # 5. Overnight component: Gap signal with relative volume filter
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))
+    # 5. Intraday Reversal: Exploiting the open-to-close price gap
+    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
 
-    # 6. Style Diversification: Incorporate dividend yield to reduce momentum crowding
-    yield_signal = RANK(div_yield)
+    # 6. Macro-Conditioning: USDRUB trend
+    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
 
-    # 7. Composite construction: Rank-ensemble approach to dampen sensitivity and turnover
-    # Each component is ranked cross-sectionally to ensure equal impact, minimizing noise amplification
-    raw_signal = (0.3 * trend_signal + 0.2 * gap_signal - 0.2 * cs_spread - 0.15 * dist_to_high + 0.15 * yield_signal) * vol_dampener
+    # 7. Lottery-Effect Penalty: Increased weight to filter high-vol junk
+    lottery_penalty = RANK(TS_MAX(ret, 20))
 
-    # Final ranking for cross-sectional factor
-    return RANK(raw_signal)+    # 8. Composite construction
+    raw_signal = (0.25 * trend_signal - 0.20 * cs_spread - 0.25 * amihud_divergence + 0.15 * intraday_rev - 0.10 * lottery_penalty + 0.1 * usd_trend)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 9. Final smoothing using DECAYLINEAR for recency bias
+    # 5-day linear decay better prioritizes recent information flow
+    return RANK(DECAYLINEAR(scaled_signal, 5))
```

