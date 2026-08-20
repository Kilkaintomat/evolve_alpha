# Фактор `7162dfc3` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    ovn_vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: scaled relative to 20-day mean
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum and Lead-Lag Interaction
    # Beta estimated on shorter window to keep up with regime shifts, enhanced by non-linear tail amplification
    beta = REGBETA(ret, mkt, 40)
    resid_ret = ret - (beta.shift(1) * mkt)
    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 40)
    momentum = DECAYLINEAR(resid_ret, 40) * (1.0 + 0.8 * SIGNEDPOWER(RANK(lead_lag), 2))

    # 3. Continuous Liquidity Gate: Direct RANK of Amihud ratio for wider dispersion
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = RANK(amihud / amihud.rolling(40).mean().fillna(method='ffill'))
    liq_gate = 1.0 - amihud_rel

    # 4. Composite Signal Construction: Fused gap and momentum with improved gating
    raw_signal = (0.7 * RANK(momentum) * liq_gate) + (0.3 * gap_alpha)

    # 5. Volatility Regime Gate: Cross-sectional ZSCORE of shorter-window Parkinson range
    # This dampens volatility spikes without the lag of long-term means
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(20).mean().fillna(method='ffill')))

    # 6. Final Ranking: Reduced EMA smoothing to preserve signal recency while lowering churn
    return RANK(EMA(raw_signal * vol_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3176 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5810 | она же до штрафа за оборот |
| `rank_ic` | +0.0371 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9460 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2278 | RankICIR на окне допуска |
| `sharpe_val` | +0.7951 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1204 | Calmar там же |
| `mdd_val` | +0.2652 | максимальная просадка там же |
| `b2_sharpe` | +0.9640 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1350 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0492 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +105.3813 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8344 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7b2d696b`; explore=`f0eb12c4`; inspirations=`f5630865`, `cd11ea1a`

## Why this mutation
The current alpha suffers from high turnover and sensitivity to liquidity spikes. By reducing the look-back window of microstructure proxies and applying non-linear scaling to the volatility gate, we improve factor stability and reduce the turnover regularizer, directly addressing the low martin_recency.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Reduced volatility gate windowing to increase sensitivity to recent market regimes and replaced static Parkinson-based dampening with a cross-sectional ZSCORE to normalize impact across the universe.** — High autocorrelation and negative martin_recency suggest the model over-reacts or reacts too slowly to market regimes; this makes the signal more responsive to recent volatility spikes while keeping the cross-section comparable.
2. **Implemented non-linear scaling on the lead-lag interaction term using SIGNEDPOWER to amplify tail signals.** — The lead-lag interaction is a strong contributor to ICIR but generic; amplifying the tails allows the factor to better capture high-conviction residual momentum events.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7162dfc3` | 46 | evolved | +3.3176 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7b2d696b` | 45 | evolved | +3.4654 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `73ca195a` | 39 | evolved | +3.1343 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b7dfa499` | 22 | evolved | +2.4707 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7b2d696b.py
+++ child/7162dfc3.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,37 +12,33 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    ovn_vol = panel['volume'].unstack('secid')
 
-    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    # 1. Volume-Weighted Overnight Gap: scaled relative to 20-day mean
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    rel_ovn_vol = vol.div(vol.rolling(20).mean())
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
     gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Residual Momentum with Lead-Lag interaction
-    beta = REGBETA(ret, mkt, 60)
+    # 2. Residual Momentum and Lead-Lag Interaction
+    # Beta estimated on shorter window to keep up with regime shifts, enhanced by non-linear tail amplification
+    beta = REGBETA(ret, mkt, 40)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
-    # Capture information diffusion lag
-    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
-    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))
+    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 40)
+    momentum = DECAYLINEAR(resid_ret, 40) * (1.0 + 0.8 * SIGNEDPOWER(RANK(lead_lag), 2))
 
-    # 3. Microstructure and New Abnormal Turnover Mechanism
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-    # Abnormal Turnover to capture institutional persistence
-    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
+    # 3. Continuous Liquidity Gate: Direct RANK of Amihud ratio for wider dispersion
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = RANK(amihud / amihud.rolling(40).mean().fillna(method='ffill'))
+    liq_gate = 1.0 - amihud_rel
 
-    # 4. Consolidated Regime Modulator
-    # FX volatility and market stress proxy combined to form a single gate
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    # 4. Composite Signal Construction: Fused gap and momentum with improved gating
+    raw_signal = (0.7 * RANK(momentum) * liq_gate) + (0.3 * gap_alpha)
+
+    # 5. Volatility Regime Gate: Cross-sectional ZSCORE of shorter-window Parkinson range
+    # This dampens volatility spikes without the lag of long-term means
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_gate = 1.0 / (1.0 + fx_vol * 20 + DECAYLINEAR(parkinson, 60))
+    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(20).mean().fillna(method='ffill')))
 
-    # 5. Combined Signal with momentum, microstructure, and institutional flow
-    # Integrating abnormal turnover increases the alpha horizon
-    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover
-
-    # 6. Final adaptive smoothing using 10-bar EMA to improve recency sensitivity
-    return RANK(EMA(raw_signal * vol_gate, 10))+    # 6. Final Ranking: Reduced EMA smoothing to preserve signal recency while lowering churn
+    return RANK(EMA(raw_signal * vol_gate, 5))
```

