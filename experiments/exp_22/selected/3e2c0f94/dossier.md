# Фактор `3e2c0f94` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum component: 60-day price change normalized by ruble value
    # Using normalized returns to focus on price trend consistency
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Overnight sentiment: Capture gap component independent of 60-day trend
    gap = (o / SHIFT(c, 1)) - 1.0

    # 3. Liquidity interaction: Abnormal relative volume
    # Captured as ratio of current volume to 60-day moving trend
    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 4. Composite signal with multiplicative interaction
    # Multiplicative interaction (RANK(mom) * RANK(norm_vol)) prioritizes momentum supported by high liquidity
    # SIGNEDPOWER(..., 1.5) provides non-linear emphasis on the extreme cross-sectional tails
    raw_mom = SIGNEDPOWER(RANK(mom), 1.5)
    raw_vol = SIGNEDPOWER(RANK(norm_vol), 1.5)
    raw_gap = RANK(gap)

    # 5. Risk-adjustment: Subtracting Parkinson volatility to filter lottery-risk
    parkinson_vol = np.log(h / l)**2
    
    # Final signal construction: additive components with interaction term
    alpha_raw = (raw_mom * raw_vol) + (0.5 * raw_gap) - (0.5 * RANK(parkinson_vol))

    # 6. Smoothing: 40-day EMA to reduce turnover while remaining more responsive than 60-day EMA
    # A shorter window improves signal decay and response to new market information
    final_factor = EMA(alpha_raw, 40)

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2297 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2856 | она же до штрафа за оборот |
| `rank_ic` | +0.0329 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2138 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3013 | RankICIR на окне допуска |
| `sharpe_val` | +0.5862 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8249 | Calmar там же |
| `mdd_val` | +0.3013 | максимальная просадка там же |
| `b2_sharpe` | +1.8181 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3403 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1237 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.3616 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9940 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e2df3fed`; explore=`704d4035`; inspirations=`c03d8f02`, `31db0be0`

## Why this mutation
The parent program suffers from excessive persistence (autocorr 0.997), leading to stale signals. By incorporating an overnight gap component and replacing static linear weights with a conditional liquidity-volume interaction, I aim to improve responsiveness to short-term anomalies while maintaining robust long-only stability.

## Insights used
- mechanism_expansion][beneficial][high]: The signal currently ignores overnight gaps. Incorporating (open/close - 1) as a separate component could provide a distinct, non-correlated source of alpha beyond the 60-day continuous momentum trend.
- strategy_mutation][harmful][high]: The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars). Reduce smoothing window or switch to adaptive decay to improve responsiveness.
- strategy_mutation][fragile][high]: The factor relies on simple rank-averaging of momentum and volume. Introducing a cross-sectional interaction (e.g., RANK(mom) * RANK(norm_vol)) might better capture the liquidity-conditioned momentum effect.

## Concrete changes from the parent
1. **Integrated an overnight gap component and introduced a multiplicative liquidity-momentum interaction.** — Adding the overnight gap captures short-term sentiment distinct from the 60-day trend, while multiplicative interaction between momentum and abnormal volume prioritizes momentum reinforced by liquidity, moving away from simple additive rank averaging.
2. **Reduced smoothing window and moved to a non-linear rank-based signal construction.** — Lowering the EMA window from 60 to 40 reduces signal latency (addressing the 0.997 autocorrelation), and using signed powers on component ranks amplifies the impact of top-decile names in the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3e2c0f94` | 9 | evolved | +3.2297 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e2df3fed.py
+++ child/3e2c0f94.py
@@ -1,39 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR
+from helper import EMA, SHIFT, RANK, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction for cross-sectional operations
+    # Core data unstacking for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
 
-    # 1. Residualized Momentum: Capture idiosyncratic return persistence
-    # Using 252-day beta to neutralize market sensitivity
-    beta = REGBETA(ret, mkt_ret, 252)
-    resid_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Momentum component: 60-day price change normalized by ruble value
+    # Using normalized returns to focus on price trend consistency
+    mom = (adj_c - SHIFT(adj_c, 60)) / val
 
-    # 2. Corwin-Schultz Spread Proxy: Capture microstructure illiquidity risk
-    # Uses the high/low range over 2 days as a proxy for bid-ask spread
-    hl_ratio = (np.log(h / l) ** 2)
-    spread_proxy = TS_MEAN(hl_ratio, 5)
+    # 2. Overnight sentiment: Capture gap component independent of 60-day trend
+    gap = (o / SHIFT(c, 1)) - 1.0
 
-    # 3. Macro Regime Modulation: Continuous FX momentum scaling
-    # Replaced binary sign with continuous intensity to avoid rigid thresholding
-    fx_trend = (fx / fx.shift(20)) - 1.0
-    macro_mod = fx_trend * 10.0 # Multiplier to align magnitude with alpha signal
+    # 3. Liquidity interaction: Abnormal relative volume
+    # Captured as ratio of current volume to 60-day moving trend
+    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)
 
-    # 4. Composite Alpha: Residual momentum interaction with microstructure
-    # Increased smoothing window to 60 days for lower turnover and higher RankIC consistency
-    smoothed_resid = DECAYLINEAR(resid_ret, 60)
+    # 4. Composite signal with multiplicative interaction
+    # Multiplicative interaction (RANK(mom) * RANK(norm_vol)) prioritizes momentum supported by high liquidity
+    # SIGNEDPOWER(..., 1.5) provides non-linear emphasis on the extreme cross-sectional tails
+    raw_mom = SIGNEDPOWER(RANK(mom), 1.5)
+    raw_vol = SIGNEDPOWER(RANK(norm_vol), 1.5)
+    raw_gap = RANK(gap)
+
+    # 5. Risk-adjustment: Subtracting Parkinson volatility to filter lottery-risk
+    parkinson_vol = np.log(h / l)**2
     
-    # Rank components individually to maintain cross-sectional stability
-    alpha_raw = RANK(smoothed_resid) - (RANK(spread_proxy) * 0.5) + (RANK(macro_mod) * 0.2)
+    # Final signal construction: additive components with interaction term
+    alpha_raw = (raw_mom * raw_vol) + (0.5 * raw_gap) - (0.5 * RANK(parkinson_vol))
 
-    # 5. Final Ranking for Signal Construction
-    # Final RANK ensures the signal is cross-sectionally stable and suitable for long-only books
-    return RANK(alpha_raw)+    # 6. Smoothing: 40-day EMA to reduce turnover while remaining more responsive than 60-day EMA
+    # A shorter window improves signal decay and response to new market information
+    final_factor = EMA(alpha_raw, 40)
+
+    return final_factor
```

