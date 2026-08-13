# Фактор `2ca0f34e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition to capture non-momentum drift
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative microstructure cost proxy
    # Replaces generic EMA with a measure of spread friction relative to liquidity depth
    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)

    # 3. Residual Momentum with 60-day window for trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Dynamic Liquidity Gate using 252-day trailing percentile
    # Adapts to market-wide shifts in liquidity regimes
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 5. Combined Signal with microstructure penalty and liquidity gating
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment scaled by volatility persistence
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final cross-sectional normalization for stable ranking
    # EMA window 8 balances responsiveness with the need for low turnover
    return RANK(EMA(raw_signal * regime_gate, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6439 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8006 | она же до штрафа за оборот |
| `rank_ic` | +0.0322 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2179 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2958 | RankICIR на окне допуска |
| `sharpe_val` | +0.9930 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3196 | Calmar там же |
| `mdd_val` | +0.2663 | максимальная просадка там же |
| `b2_sharpe` | +2.5773 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4631 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0759 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.6651 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9520 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9353 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`c3c0e53e`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `e7ca59a4`

## Why this mutation
I am introducing a dynamic liquidity-gating mechanism based on 252-day trailing percentiles to replace the static thresholding, addressing the need for regime adaptation. I am also replacing the static EMA smoothing with a turnover-relative metric for microstructure cost estimation, directly acting on the insights to reduce churn and improve signal quality.

## Insights used
- The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.
- The Corwin-Schultz spread_proxy uses a generic 20-day EMA. Microstructure frictions are better captured by the cross-sectional ratio of spread to daily turnover. Replace EMA with a turnover-relative metric.

## Concrete changes from the parent
1. **Implemented dynamic liquidity gating using 252-day rolling percentiles.** — Static thresholds fail when market-wide liquidity regimes shift. Using a rolling percentile ensures the gate adapts to current market conditions, keeping the signal relevant across different volatility environments.
2. **Replaced generic EMA spread proxy with a turnover-relative microstructure cost metric.** — Transaction costs are highly sensitive to daily liquidity. By normalizing the spread proxy by turnover, the model prioritizes assets where the spread is low relative to the depth of the market, effectively reducing execution-induced churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2ca0f34e` | 34 | evolved | +2.6439 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c3c0e53e.py
+++ child/2ca0f34e.py
@@ -1,39 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core variables for cross-sectional analysis
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Market-residualization to isolate idiosyncratic alpha
-    # Removes systemic beta exposure which currently degrades B2 performance
-    beta = REGBETA(ret, mkt, 252)
-    resid = ret - (beta.shift(1) * mkt)
+    # 1. Overnight and Intraday Gap decomposition to capture non-momentum drift
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Microstructure edge: Price range and volatility pressure
-    # Range-volatility interaction captures liquidity-induced price dislocations
-    range_vol = (high - low) / (close + 1e-9)
-    
-    # 3. Liquidity weighting using turnover and idiosyncratic range
-    # Combines range with turnover to highlight high-stress, information-dense trades
-    micro_friction = range_vol * turnover
-    
-    # 4. Residualized Alpha with Liquidity interaction
-    # Inverts the sign of idiosyncratic return to capture mean-reversion in thin liquidity
-    raw_alpha = -1.0 * (resid * RANK(micro_friction))
-    
-    # 5. Volatility adjustment to normalize for regime-specific risk
-    # Using 5-day window to align with short-term microstructure horizon
-    vol = TS_STD(resid, 5)
-    scaled_alpha = RANK(raw_alpha) / (vol + 1e-6)
-    
-    # 6. Smooth the factor to reduce turnover using a 5-day decay
-    # Matches the observed information horizon while lowering the regularizer cost
-    return RANK(DECAYLINEAR(scaled_alpha, 5))+    # 2. Turnover-relative microstructure cost proxy
+    # Replaces generic EMA with a measure of spread friction relative to liquidity depth
+    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)
+
+    # 3. Residual Momentum with 60-day window for trend persistence
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 60)
+
+    # 4. Dynamic Liquidity Gate using 252-day trailing percentile
+    # Adapts to market-wide shifts in liquidity regimes
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
+
+    # 5. Combined Signal with microstructure penalty and liquidity gating
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+
+    # 6. Parkinson Regime adjustment scaled by volatility persistence
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 7. Final cross-sectional normalization for stable ranking
+    # EMA window 8 balances responsiveness with the need for low turnover
+    return RANK(EMA(raw_signal * regime_gate, 8))
```

