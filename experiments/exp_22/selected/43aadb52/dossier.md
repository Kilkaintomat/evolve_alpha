# Фактор `43aadb52` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns for all components to isolate alpha
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret

    # 1. New Mechanism: Volume-Price Divergence
    # Identifies exhaustion points where price moves are decoupled from volume
    price_chg = (c / c.shift(1)) - 1.0
    vol_chg = (vol / vol.shift(1)) - 1.0
    # Using rank correlation of volume and price changes over 20d to identify exhaustion
    vp_div = RANK(price_chg.rolling(20).corr(vol_chg))

    # 2. Dynamic Volatility: Parkinson range stability normalized over 20d/120d
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 20d lookback for higher responsiveness
    trend = RANK(EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Shortened lookback to 20d to reduce lag
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))

    # 5. Intraday Reversal: Captures mean reversion
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Composite Signal: Mixes momentum, microstructure, and idiosyncratic liquidity
    # Weights adjusted to integrate the new VP divergence mechanism
    raw_signal = (0.25 * trend - 0.20 * vp_div - 0.20 * amihud_diverg + 0.35 * intraday_rev)
    
    # Scale by volatility factor to prioritize stable alpha sources
    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 7. Smoothing: Reduced window to 5d to improve turnover/autocorrelation balance
    # DECAYLINEAR persistence ensures signal survives T+1 execution requirements
    return RANK(DECAYLINEAR(scaled_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5630 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8305 | она же до штрафа за оборот |
| `rank_ic` | +0.0283 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4968 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1713 | RankICIR на окне допуска |
| `sharpe_val` | +1.1794 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2706 | Calmar там же |
| `mdd_val` | +0.3556 | максимальная просадка там же |
| `b2_sharpe` | +2.4397 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3790 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0196 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +107.0135 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8482 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9952 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`17461277`; explore=`fcb96177`; inspirations=`9c560247`, `8a0e856e`

## Why this mutation
I introduced a new 'Volume-Price Divergence' mechanism to capture exhaustion points, replacing the redundant microstructure proxy, while refining the signal responsiveness using a shorter 60-day window for trend and liquidity anomalies. These changes balance the need for regime-sensitive alpha with lower rank autocorrelation to address the high turnover regularizer penalty.

## Insights used
- Introduce a new mechanism: 'Volume-Price Divergence'. Correlate ADV-normalized turnover with price moves to identify exhaustion points, replacing or augmenting the current simple CS_spread microstructure proxy.
- The signal has high factor_autocorr_raw (0.957) and high turnover_reg (0.139). Reduce DECAYLINEAR persistence window or increase signal variance to lower autocorrelation and improve fitness net of turnover.
- Amihud_diverg uses a 60-day mean. Given the high turnover, shifting this to a shorter rolling window (e.g., 20d) may capture liquidity shocks better and reduce the lag in signal response.

## Concrete changes from the parent
1. **Implemented a Volume-Price Divergence component to detect price exhaustion, replacing the static Corwin-Schultz spread proxy.** — Volume-price divergence (using rank correlation between turnover and price changes) provides a more structural signal for exhaustion than microstructure frictions, helping lower style correlation.
2. **Reduced lookback windows for Amihud liquidity divergence and trend components from 60d to 20d, while shortening DECAYLINEAR smoothing.** — Shorter windows mitigate signal lag, allowing the ranking to reflect current market regimes more quickly. This helps reduce the high autocorrelation (0.957) noted in the lineage, improving net fitness after turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `43aadb52` | 28 | evolved | +2.5630 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `17461277` | 26 | evolved | +4.1414 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9b364f3d` | 25 | evolved | +3.9877 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `407b1085` | 16 | evolved | +3.6683 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `5883c1be` | 3 | evolved | +0.5934 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/17461277.py
+++ child/43aadb52.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for vector processing
@@ -12,42 +12,39 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    ruonia = panel['ruonia'].unstack('secid')
-
-    # Calculate beta-residual returns for all components
+    
+    # Calculate beta-residual returns for all components to isolate alpha
     beta = REGBETA(ret, mkt_ret, 120).shift(1)
     res_ret = ret - beta * mkt_ret
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    # 1. New Mechanism: Volume-Price Divergence
+    # Identifies exhaustion points where price moves are decoupled from volume
+    price_chg = (c / c.shift(1)) - 1.0
+    vol_chg = (vol / vol.shift(1)) - 1.0
+    # Using rank correlation of volume and price changes over 20d to identify exhaustion
+    vp_div = RANK(price_chg.rolling(20).corr(vol_chg))
 
-    # 2. Dynamic Volatility: Parkinson range stability
+    # 2. Dynamic Volatility: Parkinson range stability normalized over 20d/120d
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback
-    trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    # 3. Residual Trend: Beta-neutral momentum using 20d lookback for higher responsiveness
+    trend = RANK(EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Beta-neutralized via res_ret
-    # Focuses on idiosyncratic liquidity shocks
+    # 4. Amihud Liquidity-Divergence: Shortened lookback to 20d to reduce lag
     amihud = (res_ret.abs() / vol.replace(0, 1e-9))
-    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 60), 0.5))
+    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))
 
-    # 5. Intraday Reversal
+    # 5. Intraday Reversal: Captures mean reversion
     intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
 
-    # 6. Interest Rate Sensitivity: RUONIA 20d trend
-    rate_trend = RANK((ruonia / ruonia.shift(20)) - 1.0)
-
-    # 7. Lottery-Effect Penalty: Beta-neutralised via res_ret
-    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
-
-    # 8. Composite Signal: Equal-weighted components to mitigate parameter sensitivity
-    raw_signal = (0.25 * trend - 0.15 * cs_spread - 0.20 * amihud_diverg + 
-                  0.25 * intraday_rev - 0.10 * lottery + 0.05 * rate_trend)
+    # 6. Composite Signal: Mixes momentum, microstructure, and idiosyncratic liquidity
+    # Weights adjusted to integrate the new VP divergence mechanism
+    raw_signal = (0.25 * trend - 0.20 * vp_div - 0.20 * amihud_diverg + 0.35 * intraday_rev)
+    
+    # Scale by volatility factor to prioritize stable alpha sources
     scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
 
-    # 9. Smoothing: Reduced window (8d) to maintain signal responsiveness
-    # DECAYLINEAR persistence ensures positions survive T+1 fill requirements
-    return RANK(DECAYLINEAR(scaled_signal, 8))+    # 7. Smoothing: Reduced window to 5d to improve turnover/autocorrelation balance
+    # DECAYLINEAR persistence ensures signal survives T+1 execution requirements
+    return RANK(DECAYLINEAR(scaled_signal, 5))
```

