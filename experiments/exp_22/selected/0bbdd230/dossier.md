# Фактор `0bbdd230` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, DECAYLINEAR, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Beta-neutralized trend (60-day)
    beta = REGBETA(r, mkt_ret, 60).shift(1)
    res_ret = r - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Reversal Component: Use 60-day decay instead of 21-day sum to reduce churn
    rev = RANK(DECAYLINEAR(r, 60))

    # 3. Microstructure: Parkinson range vol to dampen signal in high-vol regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 4. Liquidity: Relative volume measure (Amihud-like)
    adv = TS_MEAN(v, 60)
    rel_liquidity = RANK(v / adv.replace(0, 1e-9))

    # 5. Lead-Lag: Correlation of stock ret with lagged market return
    # Captures information diffusion anomalies independent of standard momentum
    lead_lag = RANK(CORR(r, SHIFT(mkt_ret, 1), 60))

    # 6. Macro Regime: USDRUB continuous trend modulation
    # Using a normalized 252d trend instead of binary sign
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    usd_regime = np.tanh(usd_trend * 10.0)

    # 7. Composite Signal: Integration of trend, reversal, liquidity, and lead-lag
    raw_signal = (RANK(trend) * 0.4 - 0.2 * rev + 0.2 * rel_liquidity + 0.2 * lead_lag) * usd_regime
    
    # Normalize by Parkinson vol to dampen noisy high-vol trends
    final_signal = raw_signal / (vol_norm + 1e-9)

    # 8. Final rank cross-sectionally
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3465 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5460 | она же до штрафа за оборот |
| `rank_ic` | +0.0155 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5680 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1877 | RankICIR на окне допуска |
| `sharpe_val` | +0.3321 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4890 | Calmar там же |
| `mdd_val` | +0.4057 | максимальная просадка там же |
| `b2_sharpe` | +0.4725 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0765 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0363 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +79.7766 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9164 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9856 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`513bb5ac`; explore=`5a6a1033`; inspirations=`9b364f3d`, `e782f9d8`

## Why this mutation
I have replaced the high-turnover 21-day reversal with a more persistent 60-day decay-based signal to reduce turnover and improve signal stability. Additionally, I introduced a cross-sectional lead-lag term based on lagged market returns to better capture information diffusion anomalies, addressing the lack of performance persistence identified in previous iterations.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (103.7) significantly drags down fitness. Replace 21-day reversal with a slower, decay-based signal or increase the EMA horizon to stabilize rank autocorrelation.
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional lead-lag term (e.g., correlation of stock returns with lagged market returns) to capture information diffusion anomalies, moving away from pure momentum clones.

## Concrete changes from the parent
1. **Replaced the high-churn 21-day reversal with a 60-day decay-linear signal.** — Short-term reversals are prone to noise and high turnover costs. Using a 60-day decay-linear window enforces persistence and reduces signal turnover, which directly improves fitness by minimizing the turnover regularizer.
2. **Added a cross-sectional lead-lag factor by correlating individual returns with lagged market returns.** — Information diffusion is often slow; correlating current stock returns with past market returns helps capture lead-lag effects that pure momentum signals miss, diversifying the mechanism and reducing reliance on style-crowded strategies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0bbdd230` | 33 | evolved | +1.3465 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `513bb5ac` | 32 | evolved | +3.5458 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `327c0a0e` | 7 | evolved | +1.4423 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/513bb5ac.py
+++ child/0bbdd230.py
@@ -1,63 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, REGBETA, TS_MEAN, DECAYLINEAR, CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstacking primitives for vector processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    r = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Increased window to 120d to reduce turnover and capture structural liquidity
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 120))
+    # 1. Residual Momentum: Beta-neutralized trend (60-day)
+    beta = REGBETA(r, mkt_ret, 60).shift(1)
+    res_ret = r - beta * mkt_ret
+    trend = EMA(res_ret, 60)
 
-    # 2. Dynamic Volatility Dampener
-    # Using Parkinson range to detect regime shocks for adaptive scaling
+    # 2. Reversal Component: Use 60-day decay instead of 21-day sum to reduce churn
+    rev = RANK(DECAYLINEAR(r, 60))
+
+    # 3. Microstructure: Parkinson range vol to dampen signal in high-vol regimes
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
-    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+    vol_norm = EMA(park, 60)
 
-    # 3. Beta-neutral momentum
-    # 120d window for stability, scaled by volatility
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    # 4. Liquidity: Relative volume measure (Amihud-like)
+    adv = TS_MEAN(v, 60)
+    rel_liquidity = RANK(v / adv.replace(0, 1e-9))
 
-    # 4. Trend-following: Distance to high
-    # Favor stocks near highs (trend following) instead of mean reversion
-    dist_to_high = RANK(c / TS_MAX(c, 252))
+    # 5. Lead-Lag: Correlation of stock ret with lagged market return
+    # Captures information diffusion anomalies independent of standard momentum
+    lead_lag = RANK(CORR(r, SHIFT(mkt_ret, 1), 60))
 
-    # 5. Asymmetric Gap Signal
-    # Asymmetric: Negative gap (sell-off) is more indicative of panic-reversal
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 60)) * (1.0 + (gap < 0).astype(float)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))
+    # 6. Macro Regime: USDRUB continuous trend modulation
+    # Using a normalized 252d trend instead of binary sign
+    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
+    usd_regime = np.tanh(usd_trend * 10.0)
 
-    # 6. Cross-sectional lead-lag correlation
-    # Replaces macro_signal to capture idiosyncratic stock-market friction
-    mkt_corr = RANK(ret.rolling(20).corr(mkt_ret))
+    # 7. Composite Signal: Integration of trend, reversal, liquidity, and lead-lag
+    raw_signal = (RANK(trend) * 0.4 - 0.2 * rev + 0.2 * rel_liquidity + 0.2 * lead_lag) * usd_regime
+    
+    # Normalize by Parkinson vol to dampen noisy high-vol trends
+    final_signal = raw_signal / (vol_norm + 1e-9)
 
-    # 7. Dividend yield component for style diversity
-    yield_signal = RANK(div_yield)
-
-    # 8. Ensemble construction
-    # Weights balanced to emphasize trend and microstructure quality
-    raw_signal = (
-        0.30 * trend_signal + 
-        0.20 * gap_signal - 
-        0.15 * cs_spread + 
-        0.15 * dist_to_high + 
-        0.10 * yield_signal + 
-        0.10 * mkt_corr
-    ) * vol_dampener
-
-    # Final ranking ensures stable cross-sectional ordering
-    return RANK(raw_signal)+    # 8. Final rank cross-sectionally
+    return RANK(final_signal)
```

