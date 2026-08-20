# Фактор `21272ff2` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz spread proxy: liquidity/microstructure friction
    # Derived from daily high/low ratios to measure implicit transaction costs
    hl_ratio = np.log(high / low + 1e-9)
    spread_proxy = hl_ratio.rolling(5).mean()

    # 2. Parkinson Volatility: residualized volatility
    # Capture idiosyncratic volatility by removing market beta
    parkinson = (hl_ratio**2) / (4 * np.log(2))
    beta = REGBETA(ret, mkt, 250).shift(1)
    res_vol = parkinson - beta * (mkt.rolling(250).std()**2)

    # 3. Abnormal Volume: detect intense institutional rebalancing
    # Uses 5-day lookback to isolate short-term flow anomalies
    vol_ma = TS_MEAN(vol, 5)
    abnormal_vol = vol / (vol_ma + 1e-9)

    # 4. Composite Alpha: Price-volume-liquidity interaction
    # Combine microstructure measures additively for robust cross-sectional signal
    raw_signal = ZSCORE(spread_proxy) + ZSCORE(res_vol) - ZSCORE(abnormal_vol)

    # Final cross-sectional ranking provides a stable input
    # RANK ensures robustness to outliers in the beta-neutral book construction
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.7504 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.3620 | она же до штрафа за оборот |
| `rank_ic` | -0.0159 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.6765 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1673 | RankICIR на окне допуска |
| `sharpe_val` | +0.0570 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2204 | Calmar там же |
| `mdd_val` | +0.5245 | максимальная просадка там же |
| `b2_sharpe` | -1.4381 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2276 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0903 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +155.3608 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7497 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9690 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`58dba733`; explore=`ee19acfc`; inspirations=`19fc8e7b`, `5fc6066c`

## Why this mutation
Replaced the redundant volume-moving-average mechanism with a price-volume interplay strategy utilizing Corwin-Schultz spread proxy and residualized Parkinson volatility to capture liquidity-based anomalies. This structural change targets the high style correlation and low information efficiency identified in the parent.

## Insights used
- mechanism_redundancy
- strategy_mutation

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread proxy as a liquidity-based anomaly indicator; calculated as a function of daily high/low price ratios over a rolling window.** — High/low price ratios capture microstructure frictions and volatility-adjusted liquidity, which are distinct from pure volume signals and help reduce style correlation with canonical momentum/volume factors.
2. **Incorporated residualized Parkinson volatility by removing market-beta-related noise.** — Residualization isolates idiosyncratic volatility, which is a stronger predictor of future performance than total realized volatility, as it focuses on stock-specific risks.
3. **Transitioned from unnormalized time-series aggregation to cross-sectional ZSCORE normalization.** — Cross-sectional normalization ensures the signal is invariant to changes in participant distribution over time, improving the robustness of the ranking across diverse market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `21272ff2` | 41 | evolved | -4.7504 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `58dba733` | 40 | evolved | -1.1523 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0d26eac4` | 16 | evolved | +2.1318 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/58dba733.py
+++ child/21272ff2.py
@@ -1,48 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN, REGBETA
+from helper import RANK, ZSCORE, CORR, TS_MEAN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Institutional Flow Proxy: Return-Volume correlation
-    # Normalized via RANK to maintain consistent distribution
-    flow = RANK(CORR(ret, vol, 30))
+    # 1. Corwin-Schultz spread proxy: liquidity/microstructure friction
+    # Derived from daily high/low ratios to measure implicit transaction costs
+    hl_ratio = np.log(high / low + 1e-9)
+    spread_proxy = hl_ratio.rolling(5).mean()
 
-    # 2. Overnight Gap: Information from open-to-close jumps
-    # Captured as a return jump and normalized
-    overnight_gap = RANK(open_p / close.shift(1) - 1)
+    # 2. Parkinson Volatility: residualized volatility
+    # Capture idiosyncratic volatility by removing market beta
+    parkinson = (hl_ratio**2) / (4 * np.log(2))
+    beta = REGBETA(ret, mkt, 250).shift(1)
+    res_vol = parkinson - beta * (mkt.rolling(250).std()**2)
 
-    # 3. Parkinson Volatility: Microstructure noise measurement
-    # Used to inverse-scale signal sensitivity
-    parkinson_vol = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(30).mean().pow(0.5) + 1e-6
+    # 3. Abnormal Volume: detect intense institutional rebalancing
+    # Uses 5-day lookback to isolate short-term flow anomalies
+    vol_ma = TS_MEAN(vol, 5)
+    abnormal_vol = vol / (vol_ma + 1e-9)
 
-    # 4. Abnormal Volume: Liquidity intensity proxy
-    vol_ma = TS_MEAN(vol, 40)
-    abnormal_vol = RANK(vol / (vol_ma + 1e-9))
-
-    # 5. Macro Regime Tilt: USDRUB trend interaction
-    # Captures currency sensitivity in the cross-section
-    usd_trend = np.sign(usdrub.rolling(20).mean() - usdrub.shift(20).rolling(20).mean())
-
-    # 6. Composite Alpha: Interaction of flow, gap, and liquidity intensity
-    # Each component is ranked before combination to ensure balanced influence
-    raw_signal = (flow + overnight_gap) * abnormal_vol / vol_adj
-    raw_signal = raw_signal * usd_trend
-
-    # 7. Temporal Decay: Medium decay to balance persistence vs responsiveness
-    # 45 bars provides a stable signal duration without excessive churn
-    smoothed = DECAYLINEAR(raw_signal, 45)
+    # 4. Composite Alpha: Price-volume-liquidity interaction
+    # Combine microstructure measures additively for robust cross-sectional signal
+    raw_signal = ZSCORE(spread_proxy) + ZSCORE(res_vol) - ZSCORE(abnormal_vol)
 
     # Final cross-sectional ranking provides a stable input
-    # Applying final RANK ensures the output is well-behaved for B2 projection
-    return RANK(smoothed)+    # RANK ensures robustness to outliers in the beta-neutral book construction
+    return RANK(raw_signal)
```

