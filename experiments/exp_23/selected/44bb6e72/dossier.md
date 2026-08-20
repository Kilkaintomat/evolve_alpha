# Фактор `44bb6e72` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR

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

    # 2. Residual Momentum and Volume-Shock Lead-Lag Interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Capture lead-lag via correlation of returns with lagged volume change to exploit microstructure
    vol_delta = (ovn_vol / ovn_vol.shift(1)) - 1.0
    lead_lag = TS_CORR(resid_ret, vol_delta.shift(1), 60)
    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.5 * RANK(lead_lag))

    # 3. Continuous Liquidity Gate: RANK-normalized Amihud to maintain dispersion
    amihud = (ret.abs() / (val + 1e-9))
    liq_gate = 1.0 - RANK(amihud.rolling(20).mean())

    # 4. Composite Signal Construction: Reducing weight of gap to emphasize persistent momentum
    raw_signal = (0.6 * RANK(momentum) * liq_gate) + (0.4 * gap_alpha)

    # 5. Volatility Regime Gate: Cross-sectional Parkinson volatility ranking
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 - RANK(parkinson.rolling(60).mean().fillna(method='ffill'))

    # 6. Final Ranking: EMA(15) smoothing to minimize churn in the long-only book
    return RANK(EMA(raw_signal * (0.5 + vol_gate), 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3644 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4912 | она же до штрафа за оборот |
| `rank_ic` | +0.0273 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7348 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2629 | RankICIR на окне допуска |
| `sharpe_val` | +0.4883 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7698 | Calmar там же |
| `mdd_val` | +0.2958 | максимальная просадка там же |
| `b2_sharpe` | -0.3193 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0552 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0895 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.7146 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9588 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`7b2d696b`; explore=`f0eb12c4`; inspirations=`f5630865`, `cd11ea1a`

## Why this mutation
This model integrates a volume-based lead-lag mechanism to improve momentum persistence while stabilizing turnover with a more robust cross-sectional volatility gate. By replacing static tanh-based liquidity scaling with cross-sectional normalization, we achieve better signal dispersion and reduce the impact of high-turnover outliers.

## Insights used
- strategy_mutation
- turnover_optimization
- risk_management

## Concrete changes from the parent
1. **Implemented a lead-lag mechanism using the correlation between stock returns and lagged volume shocks to exploit microstructure-driven leads.** — This exploits the idea that volume shocks often precede price moves, providing an orthogonal signal to standard price-based momentum, which helps lower style correlation.
2. **Replaced tanh-based liquidity gating with RANK-normalized Amihud dispersion.** — Tanh functions often saturate, leading to binary signals; RANK-normalization ensures consistent signal dispersion across the cross-section, improving robustness to turnover spikes.
3. **Introduced a cross-sectional Parkinson-volatility rank to dampen factor exposure.** — Dynamic cross-sectional ranking of volatility is more stable than Z-scoring mean-based volatility, preventing regime-dependent scaling errors in the risk gate.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `44bb6e72` | 46 | evolved | +2.3644 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/44bb6e72.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,37 +12,32 @@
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
+    # 2. Residual Momentum and Volume-Shock Lead-Lag Interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
-    # Capture information diffusion lag
-    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
-    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))
+    # Capture lead-lag via correlation of returns with lagged volume change to exploit microstructure
+    vol_delta = (ovn_vol / ovn_vol.shift(1)) - 1.0
+    lead_lag = TS_CORR(resid_ret, vol_delta.shift(1), 60)
+    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.5 * RANK(lead_lag))
 
-    # 3. Microstructure and New Abnormal Turnover Mechanism
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-    # Abnormal Turnover to capture institutional persistence
-    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
+    # 3. Continuous Liquidity Gate: RANK-normalized Amihud to maintain dispersion
+    amihud = (ret.abs() / (val + 1e-9))
+    liq_gate = 1.0 - RANK(amihud.rolling(20).mean())
 
-    # 4. Consolidated Regime Modulator
-    # FX volatility and market stress proxy combined to form a single gate
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    # 4. Composite Signal Construction: Reducing weight of gap to emphasize persistent momentum
+    raw_signal = (0.6 * RANK(momentum) * liq_gate) + (0.4 * gap_alpha)
+
+    # 5. Volatility Regime Gate: Cross-sectional Parkinson volatility ranking
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_gate = 1.0 / (1.0 + fx_vol * 20 + DECAYLINEAR(parkinson, 60))
+    vol_gate = 1.0 - RANK(parkinson.rolling(60).mean().fillna(method='ffill'))
 
-    # 5. Combined Signal with momentum, microstructure, and institutional flow
-    # Integrating abnormal turnover increases the alpha horizon
-    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover
-
-    # 6. Final adaptive smoothing using 10-bar EMA to improve recency sensitivity
-    return RANK(EMA(raw_signal * vol_gate, 10))+    # 6. Final Ranking: EMA(15) smoothing to minimize churn in the long-only book
+    return RANK(EMA(raw_signal * (0.5 + vol_gate), 15))
```

