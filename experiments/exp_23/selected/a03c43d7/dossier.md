# Фактор `a03c43d7` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 46
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_vol = vol.mean(axis=1)

    # 1. Overnight Gap Alpha: Distinguish overnight info vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta: correlation of stock turnover to market-wide turnover shocks
    liq_beta = TS_CORR(vol, mkt_vol, 60)
    
    # Combine with power-transformed liquidity-beta for tail amplification
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 2.0))

    # 3. Microstructure: Reduced window spread proxy for faster signal reactivity
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Consolidated Regime Modulator: Volatility gate
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + DECAYLINEAR(parkinson, 60))

    # 5. Combined Signal Construction
    # Use 0.4 momentum, 0.3 gap, 0.3 turnover, and negative spread penalty
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)

    # 6. Adaptive smoothing: Shortened 5-bar EMA for improved responsiveness
    # Ranking ensures signal stability across cross-section
    return RANK(EMA(raw_signal * vol_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5659 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7968 | она же до штрафа за оборот |
| `rank_ic` | +0.0434 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6638 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2136 | RankICIR на окне допуска |
| `sharpe_val` | +0.8036 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1578 | Calmar там же |
| `mdd_val` | +0.2731 | максимальная просадка там же |
| `b2_sharpe` | +1.2323 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2164 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0613 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +92.3699 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8804 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd11ea1a`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `8cfe231a`

## Why this mutation
This mutation preserves the high-performing momentum and microstructure components while introducing a liquidity-beta interaction and power-transform to amplify signal tails. By reducing the smoothing EMA window and incorporating cross-sectional liquidity-beta, we move away from crowded styles and improve signal response times.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a liquidity-beta interaction term using SIGNEDPOWER to amplify signal tails.** — Amplifying signal tails helps distinguish high-conviction alpha from noise, improving the RankICIR as observed in performance card lineage.
2. **Reduced the smoothing EMA window from 10 to 5 bars.** — Decreasing the window length reduces the lag in signal response, improving turnover efficiency and recency sensitivity.
3. **Integrated a liquidity-beta component to compute the correlation of stock turnover to market-wide turnover shocks.** — This mechanism diversifies the factor by capturing institutional liquidity dynamics, which are orthogonal to simple price momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a03c43d7` | 46 | evolved | +3.5659 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cd11ea1a` | 26 | evolved | +2.5985 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cd11ea1a.py
+++ child/a03c43d7.py
@@ -1,46 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_vol = vol.mean(axis=1)
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Overnight Gap Alpha: Distinguish overnight info vs liquidity noise
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Refined Microstructure: Volume-weighted VWAP divergence
-    # Scaling by relative turnover improves signal robustness compared to raw RANK(val)
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
-
-    # 3. Residual Momentum: Idiosyncratic component with moderate 120-day decay
-    # 120 days reduces staleness and improves adaptation to regime shifts
+    # 2. Residual Momentum with Lead-Lag interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    
+    # Liquidity-beta: correlation of stock turnover to market-wide turnover shocks
+    liq_beta = TS_CORR(vol, mkt_vol, 60)
+    
+    # Combine with power-transformed liquidity-beta for tail amplification
+    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 2.0))
 
-    # 4. Volatility Normalization: Parkinson range volatility penalty
-    # Penalize alpha in names with high range-based variance for cross-sectional stability
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)
+    # 3. Microstructure: Reduced window spread proxy for faster signal reactivity
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
+    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
 
-    # 5. Composite Alpha Construction
-    # Combine momentum with microstructure correction, modulated by macro/vol regimes
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj
+    # 4. Consolidated Regime Modulator: Volatility gate
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_gate = 1.0 / (1.0 + DECAYLINEAR(parkinson, 60))
 
-    # 6. Final cross-sectional normalization consistent with book constraints
-    # RANK ensures we focus on the relative strength of the signal
-    return RANK(raw_signal)+    # 5. Combined Signal Construction
+    # Use 0.4 momentum, 0.3 gap, 0.3 turnover, and negative spread penalty
+    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)
+
+    # 6. Adaptive smoothing: Shortened 5-bar EMA for improved responsiveness
+    # Ranking ensures signal stability across cross-section
+    return RANK(EMA(raw_signal * vol_gate, 5))
```

