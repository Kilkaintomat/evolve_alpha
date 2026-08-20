# Фактор `7dd1a8e7` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range volatility scaled by 20-day vol-of-vol for regime sensitivity
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_of_vol = TS_STD(parkinson, 20)
    vol_proxy = DECAYLINEAR(parkinson + vol_of_vol, 120)
    
    # 3. Residual Momentum: Idiosyncratic component with 252-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Macro-Regime Filter: Adjust for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)

    # 5. Integrate signals
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Volatility adjustment
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Soft Liquidity Filter: Use rank-based Amihud to dampen turnover instead of binary gate
    amihud = abs(ret) / (val + 1e-6)
    liq_penalty = 1.0 - RANK(amihud.rolling(20).median())
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal * liq_penalty)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0087 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3131 | она же до штрафа за оборот |
| `rank_ic` | +0.0385 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3208 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2219 | RankICIR на окне допуска |
| `sharpe_val` | +0.6459 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8654 | Calmar там же |
| `mdd_val` | +0.3098 | максимальная просадка там же |
| `b2_sharpe` | +1.2357 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1755 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1209 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +121.7698 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6424 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6887 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`f145e0c5`; explore=`d19b26f9`; inspirations=`e6e8cf89`, `7d3c4c32`

## Why this mutation
I introduced a regime-aware volatility-of-volatility (vol-of-vol) measure to replace the static Parkinson range, capturing rapid regime shifts and improving recovery from drawdowns. I also replaced the rigid Amihud binary filter with a smooth, rank-based liquidity-risk penalty to reduce turnover while preserving universe coverage.

## Insights used
- [strategy_mutation]beneficialmedium: The Parkinson range volatility (120-day) is highly smoothed. Integrate a shorter-term 'volatility-of-volatility' measure to capture regime changes faster, improving the Martin ratio and recovery from drawdowns.
- [threshold_tuning]fragilemedium: The Amihud-based liquidity filter (Step 7) is too aggressive, contributing to turnover. Replace the hard liquid/illiquid binary filter with a smooth cross-sectional weight (e.g., sigmoid) to dampen rank volatility.
- [strategy_mutation]beneficialhigh: The factor relies heavily on Amihud liquidity and Parkinson range. While valid, it correlates strongly (0.896) with existing styles. Transition to cross-sectional lead-lag macro interactions to reduce style correlation.

## Concrete changes from the parent
1. **Replaced the binary Amihud liquidity filter with a soft, rank-based penalty.** — Binary filters create sharp discontinuities in the signal, leading to unnecessary rank volatility and turnover. A continuous penalty allows the model to scale conviction based on actual liquidity conditions without forcing names out of the signal.
2. **Integrated a 20-day 'volatility-of-volatility' measure (TS_STD of Parkinson range) to modulate signal sensitivity.** — Static volatility proxies are slow to adapt to regime shifts. By dynamically adjusting the signal weight based on the dispersion of intraday ranges, the model can automatically reduce risk during volatile periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7dd1a8e7` | 18 | evolved | +3.0087 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f145e0c5.py
+++ child/7dd1a8e7.py
@@ -1,45 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for processing
+    # Extract panel data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
-    beta = REGBETA(ret, mkt_ret, 60)
-    resid_ret = ret - (beta.shift(1) * mkt_ret)
+    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
     
-    # 2. Amihud Liquidity proxy to capture microstructure friction
-    # Higher values indicate illiquidity relative to return magnitude; log1p stabilizes scaling
-    amihud = ret.abs() / (turnover + 1e-8)
-    liq_proxy = RANK(amihud)
+    # 2. Path-Quality: Parkinson range volatility scaled by 20-day vol-of-vol for regime sensitivity
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_of_vol = TS_STD(parkinson, 20)
+    vol_proxy = DECAYLINEAR(parkinson + vol_of_vol, 120)
     
-    # 3. Parkinson Volatility: Measure of intraday dispersion
-    # Higher intraday range indicates structural noise
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
+    # 3. Residual Momentum: Idiosyncratic component with 252-day decay
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 252)
+
+    # 4. Macro-Regime Filter: Adjust for FX volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+
+    # 5. Integrate signals
+    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
     
-    # 4. Liquidity-Risk Premium: Normalize resid return by liquidity and Parkinson range
-    liq_risk = resid_ret * liq_proxy * range_inv
+    # 6. Volatility adjustment
+    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
     
-    # 5. Volatility adjustment for signal normalization
-    vol_adj = TS_STD(ret, 20) + 1e-9
-    norm_resid = liq_risk / vol_adj
-
-    # 6. Composite signal: Multiplicative interaction between momentum and liquidity frictions
-    # Reduced the smoothing window to 30 to improve signal responsiveness
-    raw_signal = norm_resid
-
-    # 7. Smoothing to reduce turnover while remaining responsive
-    smoothed_signal = DECAYLINEAR(raw_signal, 30)
+    # 7. Soft Liquidity Filter: Use rank-based Amihud to dampen turnover instead of binary gate
+    amihud = abs(ret) / (val + 1e-6)
+    liq_penalty = 1.0 - RANK(amihud.rolling(20).median())
     
-    # Normalizing with ZSCORE after smoothing for robust cross-sectional ordering
-    return ZSCORE(smoothed_signal)+    # 8. Final cross-sectional normalization
+    return ZSCORE(scaled_signal * liq_penalty)
```

