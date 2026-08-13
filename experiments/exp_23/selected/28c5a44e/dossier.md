# Фактор `28c5a44e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components for calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Parkinson-based range skewness
    # Captures intraday range asymmetry as a proxy for microstructure exhaustion
    range_val = np.log(np.maximum(high / (low + 1e-6), 1.0001))
    range_skew = range_val.rolling(40).skew()
    
    # 2. Path-Quality: Parkinson range volatility scaled for stability
    # Using 40-bar window to align with observed information decay
    vol_proxy = DECAYLINEAR(range_val**2, 40)
    
    # 3. Residual Momentum: Idiosyncratic component with synchronized 40-bar decay
    # Beta estimation window 40 to be responsive to current regime shifts
    beta = REGBETA(ret, mkt, 40)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 4. Integrate signals with rank-based liquidity filter
    # Amihud-shock intensity identifies sudden changes in tradability
    amihud = (ret.abs() / (val + 1e-10)).rolling(40).median()
    liquidity_filter = RANK(-amihud)
    
    # 5. Composite signal construction
    # Momentum adjusted by range skew to identify idiosyncratic stress
    raw_signal = (momentum + (0.5 * range_skew)) * liquidity_filter
    
    # 6. Final normalization by volatility proxy and cross-sectional rank
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7912 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8727 | она же до штрафа за оборот |
| `rank_ic` | +0.0091 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5763 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1700 | RankICIR на окне допуска |
| `sharpe_val` | +0.7651 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0501 | Calmar там же |
| `mdd_val` | +0.2799 | максимальная просадка там же |
| `b2_sharpe` | +0.1704 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0207 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0506 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.5696 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9773 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9919 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`c91978df`; explore=`b1c7bf58`; inspirations=`e6e8cf89`, `7d3c4c32`

## Why this mutation
I am combining the structural robustness of Parkinson-range vol-regime filters with a more stable, idiosyncratic microstructure signal based on high-low skew, as suggested by the program insights. By extending the decay windows and synchronizing the estimation horizons with the 40-bar decay, I expect to reduce signal turnover and improve Martin ratio consistency.

## Insights used
- strategy_mutation: Style overlap is excessive (style_max_corr=0.908). Current momentum-based mechanism is saturated. Mutation should shift from residual momentum to idiosyncratic microstructure anomalies like Amihud-shock intensity or high-low range skewness.
- turnover_optimization: Factor turnover is high (signal_turnover_ann=56.0) relative to benchmarks. The signal relies on fast microstructure (vwap_divergence, micro_gap). Use stronger decay or lower-frequency indicators to improve RankICIR and reduce turnover costs.
- parameter_tuning: Beta estimation (60 bars) vs Momentum decay (250 bars) creates a mismatch in horizon scale. Synchronize the estimation and signal windows to align with the observed 40-bar information decay horizon.

## Concrete changes from the parent
1. **Synchronized decay and estimation windows to a consistent 40-bar horizon.** — Aligning the momentum residual decay and beta estimation windows (both to 40) reduces signal noise caused by phase mismatches between the two components, likely improving the information horizon.
2. **Replaced high-churn microstructure components with a Parkinson-based range skewness metric.** — Parkinson range skewness captures market stress and regime changes more robustly than raw VWAP divergence, reducing sensitivity to execution-heavy, high-turnover signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `28c5a44e` | 16 | evolved | +0.7912 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c91978df.py
+++ child/28c5a44e.py
@@ -6,41 +6,35 @@
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack core data components for calculation
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    div = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Microstructure: Parkinson-based range skewness
+    # Captures intraday range asymmetry as a proxy for microstructure exhaustion
+    range_val = np.log(np.maximum(high / (low + 1e-6), 1.0001))
+    range_skew = range_val.rolling(40).skew()
+    
+    # 2. Path-Quality: Parkinson range volatility scaled for stability
+    # Using 40-bar window to align with observed information decay
+    vol_proxy = DECAYLINEAR(range_val**2, 40)
+    
+    # 3. Residual Momentum: Idiosyncratic component with synchronized 40-bar decay
+    # Beta estimation window 40 to be responsive to current regime shifts
+    beta = REGBETA(ret, mkt, 40)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 40)
 
-    # 2. Microstructure: Gap reversal interaction with dividend quality
-    # Combining overnight gaps with dividend yield reduces style overlap
-    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
-    intraday = (close / (open_p + 1e-6)) - 1.0
-    micro_gap = -gap * RANK(intraday.abs() + 1e-6) * RANK(div)
-
-    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
-    # Using a 180-day decay to increase stability and reduce signal churn
-    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 180)
-    
-    # 4. Residual Momentum: Isolate idiosyncratic component (250-bar decay for stability)
-    # Beta estimation window 60 to be responsive to regime shifts
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 250)
-
-    # 5. Integrate signals with rank-based scaling on liquidity
-    # Pre-processing Amihud as a rank-based multiplier stabilizes variance
-    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
+    # 4. Integrate signals with rank-based liquidity filter
+    # Amihud-shock intensity identifies sudden changes in tradability
+    amihud = (ret.abs() / (val + 1e-10)).rolling(40).median()
     liquidity_filter = RANK(-amihud)
     
-    raw_signal = (momentum - (0.05 * vwap_divergence) + (0.02 * micro_gap)) * liquidity_filter
+    # 5. Composite signal construction
+    # Momentum adjusted by range skew to identify idiosyncratic stress
+    raw_signal = (momentum + (0.5 * range_skew)) * liquidity_filter
     
     # 6. Final normalization by volatility proxy and cross-sectional rank
     scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
```

