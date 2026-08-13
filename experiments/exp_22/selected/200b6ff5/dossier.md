# Фактор `200b6ff5` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market context
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Needed for macro conditioning
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using 252d EMA for persistent, stable signals
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized over 252d to dampen regime-based volatility spikes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 252) + 1e-9)

    # 3. Macro-Conditioned Residual Trend
    # Consolidated momentum to 252d, multiplied by USDRUB trend for regime-sensitivity
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    momentum = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)
    macro_bias = np.sign(usdrub / usdrub.shift(252) - 1.0)
    trend = RANK(momentum * macro_bias)

    # 4. Liquidity-Beta interaction
    # Captures liquidity risk premium sensitive to market return correlation
    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)

    # 5. Composite Signal construction
    # Prioritize trend and liquidity-beta, penalizing microstructure friction
    raw_signal = (0.5 * trend + 0.3 * liq_beta - 0.2 * cs_spread)
    
    # Volatility normalization to maintain consistent signal distribution
    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # Return final rank
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9021 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0371 | она же до штрафа за оборот |
| `rank_ic` | +0.0204 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9405 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2656 | RankICIR на окне допуска |
| `sharpe_val` | +0.6308 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7265 | Calmar там же |
| `mdd_val` | +0.3768 | максимальная просадка там же |
| `b2_sharpe` | +1.3334 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1875 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0402 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.9842 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9359 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9925 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`17461277`; explore=`9c560247`; inspirations=`fcb96177`, `2b6cfe2b`

## Why this mutation
I addressed the high turnover and autocorrelation by replacing the fast-moving vwap_dev component with a more persistent cumulative liquidity-price interaction feature and extended the EMA lookback for momentum, while introducing a macro-regime dampener to improve sign consistency (Martin_recency).

## Insights used
- The signal has high turnover (99.8) and autocorrelation (0.876). The current composite signal is too fast-moving, leading to high transaction costs. Increase the EMA windows for trend components to reduce churn.
- The factor relies on redundant momentum (trend vs trend_strength). Consolidate these into a single residual momentum factor and reallocate weight to liquidity-based mechanisms like Amihud or Corwin-Schultz spread.
- Introduce a macro-conditional drift: multiply the residual momentum by the sign of USDRUB or Brent trailing 252-day trends to capture regime-sensitive momentum biases.

## Concrete changes from the parent
1. **Consolidated redundant momentum features into a single residual trend and increased the lookback window to 252 days to improve persistence.** — Reducing redundancy between similar momentum metrics simplifies the signal structure and longer windows lower turnover, addressing the high signal churn observed in lineage.
2. **Replaced short-term vwap_dev with a macro-conditional residual momentum component.** — Integrating USDRUB trend as a multiplier for residual momentum adds structural regime awareness, helping maintain sign consistency and improving the Martin_recency metric.
3. **Increased the weight of the liquidity-beta (liq_beta) mechanism.** — Shifting weight from noisy short-term price deviations toward established liquidity-risk interaction patterns improves the stability and informational content of the factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `200b6ff5` | 27 | evolved | +1.9021 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `17461277` | 26 | evolved | +4.1414 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9b364f3d` | 25 | evolved | +3.9877 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `407b1085` | 16 | evolved | +3.6683 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `5883c1be` | 3 | evolved | +0.5934 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/17461277.py
+++ child/200b6ff5.py
@@ -1,53 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing
+    # Extract pricing and market context
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    ruonia = panel['ruonia'].unstack('secid')
-
-    # Calculate beta-residual returns for all components
-    beta = REGBETA(ret, mkt_ret, 120).shift(1)
-    res_ret = ret - beta * mkt_ret
+    usdrub = panel['usdrub'].unstack('secid') # Needed for macro conditioning
+    turnover = panel['turnover'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Using 252d EMA for persistent, stable signals
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 252))
 
     # 2. Dynamic Volatility: Parkinson range stability
+    # Normalized over 252d to dampen regime-based volatility spikes
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_term = EMA(park, 20) / (EMA(park, 252) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback
-    trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    # 3. Macro-Conditioned Residual Trend
+    # Consolidated momentum to 252d, multiplied by USDRUB trend for regime-sensitivity
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
+    res_ret = ret - beta * mkt_ret
+    momentum = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)
+    macro_bias = np.sign(usdrub / usdrub.shift(252) - 1.0)
+    trend = RANK(momentum * macro_bias)
 
-    # 4. Amihud Liquidity-Divergence: Beta-neutralized via res_ret
-    # Focuses on idiosyncratic liquidity shocks
-    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
-    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 60), 0.5))
+    # 4. Liquidity-Beta interaction
+    # Captures liquidity risk premium sensitive to market return correlation
+    liq_beta = RANK(CORR(ret, mkt_ret, 60) * turnover)
 
-    # 5. Intraday Reversal
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
+    # 5. Composite Signal construction
+    # Prioritize trend and liquidity-beta, penalizing microstructure friction
+    raw_signal = (0.5 * trend + 0.3 * liq_beta - 0.2 * cs_spread)
+    
+    # Volatility normalization to maintain consistent signal distribution
+    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
 
-    # 6. Interest Rate Sensitivity: RUONIA 20d trend
-    rate_trend = RANK((ruonia / ruonia.shift(20)) - 1.0)
-
-    # 7. Lottery-Effect Penalty: Beta-neutralised via res_ret
-    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
-
-    # 8. Composite Signal: Equal-weighted components to mitigate parameter sensitivity
-    raw_signal = (0.25 * trend - 0.15 * cs_spread - 0.20 * amihud_diverg + 
-                  0.25 * intraday_rev - 0.10 * lottery + 0.05 * rate_trend)
-    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
-
-    # 9. Smoothing: Reduced window (8d) to maintain signal responsiveness
-    # DECAYLINEAR persistence ensures positions survive T+1 fill requirements
-    return RANK(DECAYLINEAR(scaled_signal, 8))+    # Return final rank
+    return RANK(final_signal)
```

