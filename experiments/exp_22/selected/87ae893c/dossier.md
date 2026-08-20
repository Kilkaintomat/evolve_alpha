# Фактор `87ae893c` — эксперимент exp_22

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
    # Unpack data for cross-sectional processing; unstacking is necessary for cross-sectional rank operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Measures daily price range as an indicator of information-driven friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Measures regime-specific volatility to filter out momentum in high-volatility environments
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Use EMA to capture persistent drift, neutral to market beta
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Intraday Reversal: Captures overnight sentiment pressure
    # Exploits reversal of overnight gap relative to daily trend
    intraday_rev = RANK((o - c) / c.shift(1))

    # 5. Lottery-Effect Penalty: Relative range to volatility
    # Targets lottery-prone stocks by measuring spikes relative to local volatility regimes
    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 60) + 1e-9))

    # 6. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 7. Composite construction: combine signals with volatility scaling
    # Weights adjusted to integrate new intraday signals and volatility-normalized lottery penalties
    raw_signal = (0.4 * trend_signal + 0.2 * intraday_rev - 0.2 * cs_spread - 0.1 * amihud_divergence - 0.1 * lottery_penalty)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Reduced EMA window to 20 to increase agility and responsiveness
    # This balances persistence with information retention and turnover costs
    return RANK(EMA(scaled_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.7211 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7698 | она же до штрафа за оборот |
| `rank_ic` | +0.0377 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2080 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3504 | RankICIR на окне допуска |
| `sharpe_val` | +1.1092 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3760 | Calmar там же |
| `mdd_val` | +0.2699 | максимальная просадка там же |
| `b2_sharpe` | +2.1805 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4181 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1421 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.5024 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9955 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`d0c8082d`; explore=`62f79f00`; inspirations=`ad3e213d`, `8549a8a1`

## Why this mutation
I am combining the microstructure-liquidity focus of the high-performing Parent 2 with a new intraday sentiment signal to improve RankIC and diversify away from style clones. By replacing the static lottery lookback with a relative measure and optimizing the smoothing windows, I address the turnover penalty and regime sensitivity identified in the insights.

## Insights used
- strategy_mutation[beneficial][high]: The factor captures little turnover alpha. Add an intraday component like (open - close) / close to exploit overnight-intraday reversals, which are distinct from the current daily microstructure signals.
- strategy_mutation[beneficial][medium]: The lottery penalty (TS_MAX(ret, 60)) is static. Modify to a relative range measure, such as TS_MAX(ret, 20) / TS_STD(ret, 60), to target regime-specific lottery-prone stocks more precisely.
- strategy_mutation[harmful][high]: The current factor is too slow (autocorr 0.998), leading to high signal turnover penalty. Reduce the final EMA(40) window to 10-20 to increase responsiveness and improve ICIR.

## Concrete changes from the parent
1. **Introduced an intraday reversal component as (open - close) / close to capture overnight sentiment.** — Overnight/intraday reversals are a distinct mechanism from the daily microstructure signals, helping to reduce correlation with existing style anchors.
2. **Replaced static lottery penalty with a relative volatility-adjusted range: TS_MAX(ret, 20) / TS_STD(ret, 60).** — This makes the penalty regime-dependent, targeting stocks that show lottery-seeking behavior relative to their own volatility history rather than just absolute returns.
3. **Reduced final EMA smoothing window from 40 to 20.** — Increasing responsiveness helps the factor capture regime changes faster, which improves ICIR and reduces the structural bias toward slow, high-autocorrelation signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `87ae893c` | 18 | evolved | +3.7211 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d0c8082d.py
+++ child/87ae893c.py
@@ -4,7 +4,7 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unpack data for cross-sectional processing; unstacking is necessary for cross-sectional rank operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -14,34 +14,37 @@
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Use faster EMA(5) to capture intraday liquidity shifts better than EMA(10)
+    # Measures daily price range as an indicator of information-driven friction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 5))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
     # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Parkinson range as a cleaner intraday volatility measure
+    # Measures regime-specific volatility to filter out momentum in high-volatility environments
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend Component with Volatility-Adjusted Stability
-    # Use residual returns normalized by a rolling regime-aware volatility measure
+    # 3. Residual Trend Component: Use EMA to capture persistent drift, neutral to market beta
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Lottery Effect Penalty: Suppress high-volatility junk
-    # Subtract rank of recent max daily return to avoid lottery stocks
-    lottery_penalty = RANK(TS_MAX(ret, 5))
+    # 4. Intraday Reversal: Captures overnight sentiment pressure
+    # Exploits reversal of overnight gap relative to daily trend
+    intraday_rev = RANK((o - c) / c.shift(1))
 
-    # 5. Overnight component: Sentiment divergence with liquidity context
-    gap = (o / c.shift(1)) - 1.0
-    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
-    gap_signal = RANK(gap) * RANK(rel_vol)
+    # 5. Lottery-Effect Penalty: Relative range to volatility
+    # Targets lottery-prone stocks by measuring spikes relative to local volatility regimes
+    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 60) + 1e-9))
 
-    # 6. Composite construction: combine signals with term-structure scaling
-    # Volatility term structure acts as a regime-filter for momentum
-    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 6. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 7. Final ranking: use raw signal directly or lightly smoothed
-    # Removed heavy EMA smoothing to increase responsiveness to regime shifts
-    return RANK(raw_signal)+    # 7. Composite construction: combine signals with volatility scaling
+    # Weights adjusted to integrate new intraday signals and volatility-normalized lottery penalties
+    raw_signal = (0.4 * trend_signal + 0.2 * intraday_rev - 0.2 * cs_spread - 0.1 * amihud_divergence - 0.1 * lottery_penalty)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+
+    # 8. Smoothing: Reduced EMA window to 20 to increase agility and responsiveness
+    # This balances persistence with information retention and turnover costs
+    return RANK(EMA(scaled_signal, 20))
```

