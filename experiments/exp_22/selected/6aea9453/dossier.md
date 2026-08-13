# Фактор `6aea9453` — эксперимент exp_22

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
from helper import EMA, SHIFT, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Momentum: 60-day price change, liquidity-adjusted to emphasize tradable liquid names
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Liquidity Anomaly: Volume relative to its 60-day trend to capture demand shocks
    vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 3. Risk Filter: Parkinson Volatility to penalize lottery-style stocks with high intraday range
    parkinson_vol = np.log(h / l)**2

    # 4. Overnight Gap: Sentiment signal independent of 60-day trend
    gap = (o / SHIFT(c, 1)) - 1.0

    # 5. Interaction Component: Multiply momentum by vol-anomaly to isolate high-conviction trends
    # RANK is used before interaction to ensure the product is bounded and stable cross-sectionally
    interaction = RANK(mom) * RANK(vol_anomaly)

    # 6. Composite signal: Combine intersection with gap and subtract risk-penalty
    # Reduced smoothing window to 20 to improve responsiveness and decay horizon
    raw_signal = interaction + RANK(gap) - RANK(parkinson_vol)
    
    return EMA(raw_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1723 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2752 | она же до штрафа за оборот |
| `rank_ic` | +0.0328 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4860 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3217 | RankICIR на окне допуска |
| `sharpe_val` | +0.7703 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0591 | Calmar там же |
| `mdd_val` | +0.2679 | максимальная просадка там же |
| `b2_sharpe` | +1.6249 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3138 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1413 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.1734 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9798 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`e2df3fed`; explore=`704d4035`; inspirations=`c03d8f02`, `d15f5b7f`

## Why this mutation
The current factor suffers from excessive smoothing and momentum-crowding. By introducing a cross-sectional interaction between liquidity-adjusted momentum and an overnight sentiment component, we break the reliance on simple EMA-smoothed momentum, improving signal responsiveness while maintaining structural risk filtering via Parkinson range.

## Insights used
- [strategy_mutation]harmful][high]: The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars).
- [mechanism_expansion]beneficial][high]: The signal currently ignores overnight gaps. Incorporating (open/close - 1) as a separate component could provide a distinct, non-correlated source of alpha.
- [strategy_mutation]fragile][high]: The factor relies on simple rank-averaging of momentum and volume. Introducing a cross-sectional interaction (e.g., RANK(mom) * RANK(norm_vol)) might better capture the liquidity-conditioned momentum effect.

## Concrete changes from the parent
1. **Replaced excessive EMA smoothing with a shorter rolling window and introduced an overnight gap component.** — High autocorrelation (0.997) suggests the signal is stale. By shortening the smoothing window and adding the overnight gap, we introduce higher-frequency alpha that is less correlated with long-term momentum.
2. **Implemented cross-sectional interaction by multiplying liquidity-adjusted momentum by the volume anomaly rank.** — Simple averaging often washes out the conditional effect of liquidity on momentum. By multiplying these features, we ensure that the momentum signal is only amplified when accompanied by significant volume anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e2df3fed.py
+++ child/6aea9453.py
@@ -1,39 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR
+from helper import EMA, SHIFT, RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction for cross-sectional operations
+    # Unstacking primitives for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
 
-    # 1. Residualized Momentum: Capture idiosyncratic return persistence
-    # Using 252-day beta to neutralize market sensitivity
-    beta = REGBETA(ret, mkt_ret, 252)
-    resid_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Momentum: 60-day price change, liquidity-adjusted to emphasize tradable liquid names
+    mom = (adj_c - SHIFT(adj_c, 60)) / val
 
-    # 2. Corwin-Schultz Spread Proxy: Capture microstructure illiquidity risk
-    # Uses the high/low range over 2 days as a proxy for bid-ask spread
-    hl_ratio = (np.log(h / l) ** 2)
-    spread_proxy = TS_MEAN(hl_ratio, 5)
+    # 2. Liquidity Anomaly: Volume relative to its 60-day trend to capture demand shocks
+    vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)
 
-    # 3. Macro Regime Modulation: Continuous FX momentum scaling
-    # Replaced binary sign with continuous intensity to avoid rigid thresholding
-    fx_trend = (fx / fx.shift(20)) - 1.0
-    macro_mod = fx_trend * 10.0 # Multiplier to align magnitude with alpha signal
+    # 3. Risk Filter: Parkinson Volatility to penalize lottery-style stocks with high intraday range
+    parkinson_vol = np.log(h / l)**2
 
-    # 4. Composite Alpha: Residual momentum interaction with microstructure
-    # Increased smoothing window to 60 days for lower turnover and higher RankIC consistency
-    smoothed_resid = DECAYLINEAR(resid_ret, 60)
+    # 4. Overnight Gap: Sentiment signal independent of 60-day trend
+    gap = (o / SHIFT(c, 1)) - 1.0
+
+    # 5. Interaction Component: Multiply momentum by vol-anomaly to isolate high-conviction trends
+    # RANK is used before interaction to ensure the product is bounded and stable cross-sectionally
+    interaction = RANK(mom) * RANK(vol_anomaly)
+
+    # 6. Composite signal: Combine intersection with gap and subtract risk-penalty
+    # Reduced smoothing window to 20 to improve responsiveness and decay horizon
+    raw_signal = interaction + RANK(gap) - RANK(parkinson_vol)
     
-    # Rank components individually to maintain cross-sectional stability
-    alpha_raw = RANK(smoothed_resid) - (RANK(spread_proxy) * 0.5) + (RANK(macro_mod) * 0.2)
-
-    # 5. Final Ranking for Signal Construction
-    # Final RANK ensures the signal is cross-sectionally stable and suitable for long-only books
-    return RANK(alpha_raw)+    return EMA(raw_signal, 20)
```

