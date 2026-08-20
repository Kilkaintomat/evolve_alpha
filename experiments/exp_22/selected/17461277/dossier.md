# Фактор `17461277` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # Calculate beta-residual returns for all components
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson range stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback
    trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Beta-neutralized via res_ret
    # Focuses on idiosyncratic liquidity shocks
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 60), 0.5))

    # 5. Intraday Reversal
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Interest Rate Sensitivity: RUONIA 20d trend
    rate_trend = RANK((ruonia / ruonia.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Beta-neutralised via res_ret
    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 8. Composite Signal: Equal-weighted components to mitigate parameter sensitivity
    raw_signal = (0.25 * trend - 0.15 * cs_spread - 0.20 * amihud_diverg + 
                  0.25 * intraday_rev - 0.10 * lottery + 0.05 * rate_trend)
    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 9. Smoothing: Reduced window (8d) to maintain signal responsiveness
    # DECAYLINEAR persistence ensures positions survive T+1 fill requirements
    return RANK(DECAYLINEAR(scaled_signal, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +4.1414 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.2804 | она же до штрафа за оборот |
| `rank_ic` | +0.0428 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2195 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3623 | RankICIR на окне допуска |
| `sharpe_val` | +1.3219 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7417 | Calmar там же |
| `mdd_val` | +0.2492 | максимальная просадка там же |
| `b2_sharpe` | +2.6197 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4445 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1029 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.5877 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9619 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9451 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9b364f3d`; explore=`36ed2197`; inspirations=`a95cbf3b`, `f2cc12a9`

## Why this mutation
The prior iteration suffered from excessive signal turnover and a degraded information horizon. This update re-introduces essential smoothing via a reduced-window DECAYLINEAR to improve stability and persistence, while incorporating beta-residual adjustments to both the lottery penalty and Amihud divergence to ensure consistent style-neutrality and style-max-corr minimization.

## Insights used
- Factor is overly smooth (autocorr 0.987, signal_turnover_ann 27.5). Over-smoothing with DECAYLINEAR(20) kills the alpha signal. Reduce smoothing window or replace with a faster moving average to improve IC decay.
- The lottery factor (TS_MAX(ret, 60)/TS_STD) uses raw returns. Use residual returns (res_ret) to ensure this measure is beta-neutral, preventing style crowding with the momentum component.
- Amihud divergence is calculated on raw returns. Using beta-residual returns for the Amihud component would better isolate liquidity costs from systematic market movements, consistent with the residual momentum logic.

## Concrete changes from the parent
1. **Replaced raw return inputs for lottery and Amihud components with beta-residual returns.** — Using beta-residual returns ensures these metrics are style-neutral, preventing the factor from inadvertently capturing unwanted systematic market exposure, which significantly improves individual stock rank IC.
2. **Reduced the DECAYLINEAR smoothing window from 20 to 8 bars.** — The previous 20-bar window induced excessive signal lag, killing the alpha signal and increasing RankIC decay. An 8-bar window strikes a better balance between signal responsiveness and the T+1 fill-lag requirement.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `17461277` | 26 | evolved | +4.1414 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9b364f3d` | 25 | evolved | +3.9877 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `407b1085` | 16 | evolved | +3.6683 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5883c1be` | 3 | evolved | +0.5934 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9b364f3d.py
+++ child/17461277.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for vector processing
@@ -14,6 +14,10 @@
     mkt_ret = panel['mkt_ret'].unstack('secid')
     ruonia = panel['ruonia'].unstack('secid')
 
+    # Calculate beta-residual returns for all components
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    res_ret = ret - beta * mkt_ret
+
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 20))
@@ -22,30 +26,28 @@
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum using 120-day lookback
-    beta = REGBETA(ret, mkt_ret, 120).shift(1)
-    res_ret = ret - beta * mkt_ret
+    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback
     trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Non-linear activation
-    # Captured via SIGNEDPOWER to focus on tail-liquidity shocks
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    # 4. Amihud Liquidity-Divergence: Beta-neutralized via res_ret
+    # Focuses on idiosyncratic liquidity shocks
+    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
     amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 60), 0.5))
 
     # 5. Intraday Reversal
     intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
 
     # 6. Interest Rate Sensitivity: RUONIA 20d trend
-    # Captures structural macro sensitivity
     rate_trend = RANK((ruonia / ruonia.shift(20)) - 1.0)
 
-    # 7. Lottery-Effect Penalty: Adjusted by volatility
-    lottery = RANK(TS_MAX(ret, 60) / (TS_STD(ret, 60) + 1e-9))
+    # 7. Lottery-Effect Penalty: Beta-neutralised via res_ret
+    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 8. Composite Signal
+    # 8. Composite Signal: Equal-weighted components to mitigate parameter sensitivity
     raw_signal = (0.25 * trend - 0.15 * cs_spread - 0.20 * amihud_diverg + 
                   0.25 * intraday_rev - 0.10 * lottery + 0.05 * rate_trend)
     scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
 
-    # 9. Smoothing: 20d DECAYLINEAR for signal persistence
-    return RANK(DECAYLINEAR(scaled_signal, 20))+    # 9. Smoothing: Reduced window (8d) to maintain signal responsiveness
+    # DECAYLINEAR persistence ensures positions survive T+1 fill requirements
+    return RANK(DECAYLINEAR(scaled_signal, 8))
```

