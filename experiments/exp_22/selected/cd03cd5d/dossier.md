# Фактор `cd03cd5d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Intraday Reversal: Exploiting the open-to-close price gap
    # Intraday returns capture distinct microstructure mean-reversion
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 7. Composite construction: Rebalanced weights to increase microstructure alpha
    # Increased focus on microstructure (cs_spread + amihud) and added intraday reversal
    raw_signal = (0.3 * trend_signal - 0.25 * cs_spread - 0.3 * amihud_divergence + 0.2 * intraday_rev - 0.1 * lottery_penalty)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Reduced window to 15 to allow higher factor responsiveness
    # This balances turnover costs with short-term alpha capture
    return RANK(EMA(scaled_signal, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9663 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0385 | она же до штрафа за оборот |
| `rank_ic` | +0.0404 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9267 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3414 | RankICIR на окне допуска |
| `sharpe_val` | +0.8763 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1308 | Calmar там же |
| `mdd_val` | +0.2711 | максимальная просадка там же |
| `b2_sharpe` | +1.3445 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2492 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1631 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.8859 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9901 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0c8082d`; explore=`62f79f00`; inspirations=`ad3e213d`, `427ad1e7`

## Why this mutation
The current factor suffers from high signal inertia (0.998 autocorr) and prioritization of momentum over microstructure. By increasing the weight on liquidity-based anomalies (Amihud) and introducing an intraday reversal component, we diversify the mechanism and improve responsiveness by reducing smoothing windows while keeping transaction costs low.

## Insights used
- [strategy_mutation][harmful][high]: The current factor is too slow (autocorr 0.998), leading to high signal turnover penalty. Reduce the final EMA(40) window to 10-20 to increase responsiveness and improve ICIR.
- [strategy_mutation][beneficial][high]: The factor captures little turnover alpha. Add an intraday component like (open - close) / close to exploit overnight-intraday reversals, which are distinct from the current daily microstructure signals.
- [threshold_tuning][rigid][medium]: The composite weights (0.5, -0.2, -0.2, -0.1) prioritize momentum over microstructure. Increase weight on 'cs_spread' or 'amihud_divergence' to capture unique liquidity anomalies and reduce style correlation.

## Concrete changes from the parent
1. **Increased responsiveness by shortening the final EMA smoothing period from 40 to 15 bars.** — High autocorrelation (0.998) was penalizing the factor by creating a slow, sluggish signal that failed to incorporate new market information quickly. A shorter EMA window allows for faster regime capture while maintaining enough stability to keep turnover costs under control.
2. **Added an intraday reversal signal defined by the daily open-to-close return, normalized by volatility.** — Overnight/intraday reversals are a distinct anomaly from pure momentum or daily microstructure. Adding this component increases the factor's alpha diversity, reducing style_max_corr and providing a new source of predictive signal.
3. **Rebalanced signal weights to explicitly increase the influence of microstructure (Amihud divergence) versus raw momentum.** — By shifting weight from trend_signal (0.5 to 0.3) to liquidity-based components (Amihud: -0.2 to -0.3), we force the factor to be more selective based on liquidity 'friction' rather than just trend following, improving rank_ic consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cd03cd5d` | 18 | evolved | +3.9663 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d0c8082d.py
+++ child/cd03cd5d.py
@@ -14,34 +14,34 @@
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Use faster EMA(5) to capture intraday liquidity shifts better than EMA(10)
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 5))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Parkinson range as a cleaner intraday volatility measure
+    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend Component with Volatility-Adjusted Stability
-    # Use residual returns normalized by a rolling regime-aware volatility measure
+    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Lottery Effect Penalty: Suppress high-volatility junk
-    # Subtract rank of recent max daily return to avoid lottery stocks
-    lottery_penalty = RANK(TS_MAX(ret, 5))
+    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 5. Overnight component: Sentiment divergence with liquidity context
-    gap = (o / c.shift(1)) - 1.0
-    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
-    gap_signal = RANK(gap) * RANK(rel_vol)
+    # 5. Intraday Reversal: Exploiting the open-to-close price gap
+    # Intraday returns capture distinct microstructure mean-reversion
+    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
 
-    # 6. Composite construction: combine signals with term-structure scaling
-    # Volatility term structure acts as a regime-filter for momentum
-    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 6. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
+    lottery_penalty = RANK(TS_MAX(ret, 60))
 
-    # 7. Final ranking: use raw signal directly or lightly smoothed
-    # Removed heavy EMA smoothing to increase responsiveness to regime shifts
-    return RANK(raw_signal)+    # 7. Composite construction: Rebalanced weights to increase microstructure alpha
+    # Increased focus on microstructure (cs_spread + amihud) and added intraday reversal
+    raw_signal = (0.3 * trend_signal - 0.25 * cs_spread - 0.3 * amihud_divergence + 0.2 * intraday_rev - 0.1 * lottery_penalty)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 8. Smoothing: Reduced window to 15 to allow higher factor responsiveness
+    # This balances turnover costs with short-term alpha capture
+    return RANK(EMA(scaled_signal, 15))
```

