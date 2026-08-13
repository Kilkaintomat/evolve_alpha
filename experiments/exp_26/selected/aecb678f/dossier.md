# Фактор `aecb678f` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, DECAYLINEAR, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure Alpha: Decomposing return into intraday and overnight
    # Captured as independent sources of information drift
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0

    # 2. Liquidity penalty using a 20-day median turnover to avoid slippage
    # Normalized by rank to keep the distribution stable cross-sectionally
    liq_factor = 1.0 / (1.0 + RANK(turnover.rolling(20).median()))

    # 3. Alpha Synthesis: Use shorter horizon DECAYLINEAR (15) to reduce signal lag
    # Components are blended and weighted by liquidity
    raw_signal = (DECAYLINEAR(overnight, 15) + DECAYLINEAR(intraday, 15)) * liq_factor

    # 4. Beta Neutralization: Isolate firm-specific idiosyncratic alpha component
    # Using a standard 60-day window for robust beta estimation
    beta = REGBETA(ret, mkt, 60)
    resid = raw_signal - (beta.shift(1) * mkt)

    # 5. Volatility Scaling: Parkinson range for individual tail-risk assessment
    # Parkinson vol better captures the intraday volatility regime than standard deviation
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
    
    # Final signal output normalized by individual Parkinson risk
    final_signal = resid / (1.0 + parkinson_vol)

    # Ensure output is cross-sectionally ranked for the B2 projection
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0350 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1824 | она же до штрафа за оборот |
| `rank_ic` | +0.0168 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0313 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0018 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2117 | RankICIR на окне допуска |
| `sharpe_val` | +0.6604 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9268 | Calmar там же |
| `mdd_val` | +0.2927 | максимальная просадка там же |
| `b2_sharpe` | +0.5641 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0885 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0615 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.9710 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9941 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9962 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`f1093ed1`; explore=`0e003fd8`; inspirations=`d95b3c89`, `0e3e9157`

## Why this mutation
I am synthesizing the microstructure-based drift from Parent 1 with a more robust, liquidity-adaptive signal structure from Parent 2. By replacing the long-horizon EMA with a shorter, regime-aware Parkinson-volatility-scaled signal, I aim to improve the Martin ratio and reduce reliance on slow-moving momentum components.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal relies on long-horizon EMAs (40d). The low RankIC (0.0195) and high decay horizon (40.0) suggest slow information leakage. Introduce shorter term microstructure signals (e.g., Amihud or intraday gaps).
- [threshold_tuning][beneficial][medium]: The turnover regularizer (0.152) is significantly dragging down fitness due to high signal turnover (60.8). Decrease the EMA window or use a smoother decay function to improve rank autocorrelation and reduce churn.
- [policy_bias_optimization][beneficial][medium]: The vol_regime (TS_RANK(TS_STD(mkt, 20), 252)) is market-wide and static. Use security-specific volatility scaling (e.g., Parkinson range) to dynamically adjust position weights based on individual asset tail risk.

## Concrete changes from the parent
1. **Replaced the 40-day EMA components with a 15-day DECAYLINEAR filter to shorten the information horizon and capture faster price-volume dynamics.** — The existing 40-day EMA was causing high lag and slow response to regime shifts. Shortening the window aligns the signal horizon with the empirical decay observed in the RankIC data.
2. **Implemented security-specific Parkinson volatility normalization instead of market-wide TS_RANK scaling.** — Market-wide volatility scaling is too coarse for cross-sectional ranking. Security-specific Parkinson range captures individual asset risk regimes more accurately, leading to better idiosyncratic signal isolation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aecb678f` | 17 | evolved | +0.0350 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f1093ed1` | 16 | evolved | +0.0692 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4f08f7e3` | 10 | evolved | +1.4894 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `08b9a653` | 5 | evolved | +2.4167 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `6c171880` | 4 | evolved | +1.3759 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `5b023ca6` | 3 | evolved | +2.0043 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f1093ed1.py
+++ child/aecb678f.py
@@ -1,46 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, EMA, DECAYLINEAR, REGBETA
+from helper import RANK, REGBETA, EMA, DECAYLINEAR, TS_RANK, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data primitives for cross-sectional operations
+    # Unstack core primitives
     c = panel['adj_close'].unstack('secid')
-    c_lag = c.shift(1)
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure Alpha: Intraday pressure and Overnight Gap logic
-    # Captures intraday drift and overnight information flow, normalized by volume
-    intra_drift = (c / o) - 1.0
-    overnight_gap = (o / c_lag) - 1.0
-    conviction = (ret * v).rolling(20).mean() / (v.rolling(20).mean() + 1e-9)
-    micro_signal = (intra_drift + 0.5 * overnight_gap) * conviction
+    # 1. Microstructure Alpha: Decomposing return into intraday and overnight
+    # Captured as independent sources of information drift
+    overnight = (o / c.shift(1)) - 1.0
+    intraday = (c / o) - 1.0
 
-    # 2. Liquidity-conditioned trend component (Amihud)
-    # Penalizes illiquid instruments to avoid trading execution slippage risks
-    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
-    liq_factor = 1.0 / (1.0 + 5.0 * amihud)
+    # 2. Liquidity penalty using a 20-day median turnover to avoid slippage
+    # Normalized by rank to keep the distribution stable cross-sectionally
+    liq_factor = 1.0 / (1.0 + RANK(turnover.rolling(20).median()))
 
-    # 3. Alpha Synthesis & Smoothing
-    # Increased window to 120 to reduce turnover and focus on persistent anomalies
-    raw_alpha = micro_signal * liq_factor
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
+    # 3. Alpha Synthesis: Use shorter horizon DECAYLINEAR (15) to reduce signal lag
+    # Components are blended and weighted by liquidity
+    raw_signal = (DECAYLINEAR(overnight, 15) + DECAYLINEAR(intraday, 15)) * liq_factor
 
-    # 4. Beta-Neutralization & Volatility Scaling
-    # Ensures the signal is idiosyncratic and scaled by smoothed Parkinson risk
+    # 4. Beta Neutralization: Isolate firm-specific idiosyncratic alpha component
+    # Using a standard 60-day window for robust beta estimation
     beta = REGBETA(ret, mkt, 60)
-    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)
+    resid = raw_signal - (beta.shift(1) * mkt)
 
-    # Parkinson Volatility smoothed with EMA to reduce signal noise in the denominator
-    parkinson_vol = ((np.log(h) - np.log(l))**2).rolling(60).mean().pow(0.5)
-    vol_smooth = EMA(parkinson_vol, span=20)
-    final_signal = neutral_alpha / (vol_smooth + 1e-9)
+    # 5. Volatility Scaling: Parkinson range for individual tail-risk assessment
+    # Parkinson vol better captures the intraday volatility regime than standard deviation
+    log_range = np.log(h / (l + 1e-9))
+    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
+    
+    # Final signal output normalized by individual Parkinson risk
+    final_signal = resid / (1.0 + parkinson_vol)
 
-    # Final cross-sectional normalization ensures ranking consistency for the Beta-Neutral book
-    return ZSCORE(final_signal)+    # Ensure output is cross-sectionally ranked for the B2 projection
+    return RANK(final_signal)
```

