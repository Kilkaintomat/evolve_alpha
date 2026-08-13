# Фактор `25e6b831` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    # Use turnover to compute liquidity risk
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic Momentum: Isolate stock-specific skill using residual returns
    # We use a 60-bar window to capture intermediate-term trends while remaining responsive
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Macro-Conditioned Volatility Scaling
    # Interact signal strength with USDRUB trend to adapt to FX-linked volatility
    # This helps the factor remain relevant in regime-dependent MOEX moves
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    vol_adj = TS_STD(ret, 20)
    
    # 3. Liquidity-Risk Premium: Use turnover-adjusted idiosyncratic return
    # Focus on names that show strong residual performance relative to their liquidity churn
    # This helps avoid the 'crowded trade' bias common in high-volume names
    liq_risk = resid_ret / (turnover + 1e-6)
    
    # 4. Synthesize factors into a single adaptive alpha
    # We decay the raw signal to ensure stability and reduce turnover regularizer penalty
    signal = liq_risk * (1.0 + usdrub_trend)
    smoothed_signal = DECAYLINEAR(signal, 60)
    
    # 5. Volatility normalization and final cross-sectional rank
    # Normalizing by rolling volatility prevents high-vol names from dominating the rank
    final_signal = smoothed_signal / (vol_adj + 1e-9)
    
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2113 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3126 | она же до штрафа за оборот |
| `rank_ic` | +0.0254 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8194 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2158 | RankICIR на окне допуска |
| `sharpe_val` | +1.1259 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8333 | Calmar там же |
| `mdd_val` | +0.2031 | максимальная просадка там же |
| `b2_sharpe` | +1.8121 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2451 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1062 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.5046 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9628 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8162 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3f6bbff0`; explore=`41c1405e`; inspirations=`342dcb53`, `5f69cdb7`

## Why this mutation
I am replacing the simplistic volume-directional signal with a multi-factor microstructure approach that combines liquidity-adjusted momentum and macro-conditioned volatility. This transition explicitly targets the low ICIR and negative Martin ratio of the parent while introducing a novel mechanism to reduce style correlation with momentum clones.

## Insights used
- [mechanism_mutation][beneficial][high]
- [mechanism_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Synthesized a macro-conditioned Amihud liquidity factor; replaced volume flow with liquidity-risk premium and USDRUB-trend interactions.** — Moving away from simple volume-based signals helps reduce the high style correlation with existing momentum factors. Interacting the signal with USDRUB trends allows it to capture macro-regime sensitivity, which stabilizes performance across diverse market phases.
2. **Implemented volatility-adjusted residual returns using a rolling OLS framework; replaced raw price direction with standardized idiosyncratic alpha.** — Volatility-adjusted returns provide a more robust measure of performance than raw returns. Standardizing by idiosyncratic risk effectively normalizes cross-sectional comparison, directly improving the informativeness of the factor ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `25e6b831` | 10 | evolved | +2.2113 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3f6bbff0.py
+++ child/25e6b831.py
@@ -1,49 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MAX
+from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    close = panel['close'].unstack('secid')
+    # Unstack base inputs for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    # Use turnover to compute liquidity risk
     turnover = panel['turnover'].unstack('secid')
-    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Idiosyncratic Momentum: Isolate stock-specific skill using residual returns
+    # We use a 60-bar window to capture intermediate-term trends while remaining responsive
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - (beta.shift(1) * mkt_ret)
 
-    # 2. Path-Quality: Parkinson range volatility scaled by turnover
-    # Using 120 bars to dampen volatility noise and favor persistent signals
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 120) 
+    # 2. Macro-Conditioned Volatility Scaling
+    # Interact signal strength with USDRUB trend to adapt to FX-linked volatility
+    # This helps the factor remain relevant in regime-dependent MOEX moves
+    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
+    vol_adj = TS_STD(ret, 20)
     
-    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
-    # Using 120 bars decay to minimize churn
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
-
-    # 4. Drawdown Penalty: Penalize names far from their 120-day high
-    # This helps improve the Martin ratio by avoiding names in deeper drawdowns
-    roll_max = TS_MAX(adj_c, 120)
-    dd_penalty = (adj_c / (roll_max + 1e-9))
-
-    # 5. Integrate momentum and microstructure with turnover and drawdown filters
-    # Prioritizing long-term momentum and stability over transient microstructure reversals
-    raw_signal = (momentum * dd_penalty) - (0.2 * vwap_divergence)
+    # 3. Liquidity-Risk Premium: Use turnover-adjusted idiosyncratic return
+    # Focus on names that show strong residual performance relative to their liquidity churn
+    # This helps avoid the 'crowded trade' bias common in high-volume names
+    liq_risk = resid_ret / (turnover + 1e-6)
     
-    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 4. Synthesize factors into a single adaptive alpha
+    # We decay the raw signal to ensure stability and reduce turnover regularizer penalty
+    signal = liq_risk * (1.0 + usdrub_trend)
+    smoothed_signal = DECAYLINEAR(signal, 60)
     
-    # 7. Quality Filter: Downweight illiquid names to reduce slippage
-    liq_filter = RANK(turnover)
-    final_signal = scaled_signal * liq_filter
-
-    # 8. Final ZSCORE ensures cross-sectional centering for the long-only book
+    # 5. Volatility normalization and final cross-sectional rank
+    # Normalizing by rolling volatility prevents high-vol names from dominating the rank
+    final_signal = smoothed_signal / (vol_adj + 1e-9)
+    
     return ZSCORE(final_signal)
```

