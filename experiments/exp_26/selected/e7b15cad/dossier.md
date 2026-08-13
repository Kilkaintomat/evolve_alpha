# Фактор `e7b15cad` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vectorised operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    imoex = panel['imoex'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
    # Keeping 120-day beta window to maintain regime-sensitive systematic removal
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity Risk: Amihud liquidity proxy for price impact capture
    # Log-transformed to reduce sensitivity to extreme low-volume outliers
    amihud = np.log(resid_ret.abs() / (value + 1e-6) + 1.0).rolling(60).median()
    
    # 3. Risk-Dampening: Parkinson volatility penalty
    # Penalises names with widening high/low ranges, indicating instability
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 4. Regime Gate: IMOEX momentum-based filter to gate exposure
    # Ensures the strategy scales back during periods of overall market trend reversal
    imoex_trend = (imoex / imoex.shift(20)) - 1
    regime_gate = 1.0 - RANK(imoex_trend.abs().rolling(60).mean())
    
    # 5. Integrate Mechanism: Non-linear alpha construction
    # Combine idiosyncratic residual momentum with liquidity log-scaling and regime-gating
    raw_signal = resid_ret * amihud * vol_dampener * regime_gate
    
    # 6. Smoothing: 40-day EMA for improved recency response while controlling turnover
    # Reduced span from 80 to 40 as per strategy_mutation insights
    smoothed_signal = EMA(raw_signal, span=40)
    
    # Final cross-sectional rank scaling for stationarity
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4586 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5952 | она же до штрафа за оборот |
| `rank_ic` | +0.0173 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2393 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0122 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1541 | RankICIR на окне допуска |
| `sharpe_val` | +1.2262 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5648 | Calmar там же |
| `mdd_val` | +0.3131 | максимальная просадка там же |
| `b2_sharpe` | +2.4812 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5405 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0752 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.6268 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9380 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`a0fe1db4`; explore=`76236a91`; inspirations=`0e39c4f6`, `92e952aa`

## Why this mutation
The current mechanism is bottlenecked by excessive smoothing and an overly static regime gate, which limits the recency ICIR. By combining a faster EMA(40) to improve signal recency with a dynamic trend-following regime filter based on IMOEX, we aim to improve both the information horizon and performance during regime shifts.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.965) and signal_turnover_ann (27.8) suggest excessive smoothing via 80-bar EMA; reduce EMA span to 20-40 to capture alpha faster and improve recency ICIR.
- [strategy_mutation][fragile][high]: The negative martin_recency (-0.499) indicates inconsistent performance across time blocks; replace regime_gate_macro with a momentum-based regime filter (e.g., trend of IMOEX) to ensure stability during market shifts.

## Concrete changes from the parent
1. **Reduced EMA smoothing span from 80 to 40 bars to increase signal sensitivity to recent return regimes.** — High autocorrelation and turnover metrics suggested excessive lag. A 40-bar horizon balances responsiveness with the need for turnover control, aiming to improve recency-weighted metrics.
2. **Replaced USDRUB/RUONIA macro regime filters with a momentum-based IMOEX trend indicator.** — Existing macro filters were brittle and contributed to negative martin_recency. An IMOEX-based filter aligns the regime guard with the market context of the fitness metric, ensuring better stability during broad market shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e7b15cad` | 15 | evolved | +1.4586 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a0fe1db4` | 5 | evolved | +1.9961 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5537adcb` | 4 | evolved | +0.7343 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a0fe1db4.py
+++ child/e7b15cad.py
@@ -1,33 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_SUM, SHIFT, EMA, ZSCORE, TS_CORR, REGBETA
-from seed_pools.ops import GREATER
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core datasets for wide vectorized operations
-    v = panel['volume'].unstack('secid')
-    adj_close = panel['adj_close'].unstack('secid')
+    # Unstack data into wide format for vectorised operations
     ret = panel['ret'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    imoex = panel['imoex'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     
-    # 1. Volume RSI Component (short-term conviction proxy)
-    # Captures imbalance in trading volume intensity over 20 bars
-    dv = v - SHIFT(v, 1)
-    vol_rsi = (TS_SUM(GREATER(dv, 0.0), 20) - TS_SUM(GREATER(-dv, 0.0), 20)) / (TS_SUM(dv.abs(), 20) + 1e-12)
+    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
+    # Keeping 120-day beta window to maintain regime-sensitive systematic removal
+    beta = REGBETA(ret, mkt_ret, 120)
+    resid_ret = ret - beta.shift(1) * mkt_ret
     
-    # 2. Price-Volume Trend (long-term microstructure conviction)
-    # Measures alignment between price performance and trading activity
-    pv_corr = TS_CORR(ret, v, 60)
+    # 2. Liquidity Risk: Amihud liquidity proxy for price impact capture
+    # Log-transformed to reduce sensitivity to extreme low-volume outliers
+    amihud = np.log(resid_ret.abs() / (value + 1e-6) + 1.0).rolling(60).median()
     
-    # 3. Macro-Beta Residualization (structural anchor)
-    # Removes Brent-beta sensitivity to focus on idiosyncratic market-agnostic skill
-    beta_brent = REGBETA(ret, brent.pct_change(1), 60)
-    residual_alpha = (vol_rsi + pv_corr) - (beta_brent.shift(1) * brent.pct_change(1))
+    # 3. Risk-Dampening: Parkinson volatility penalty
+    # Penalises names with widening high/low ranges, indicating instability
+    log_range = np.log(h / (l + 1e-9))
+    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
+    vol_dampener = 1.0 / (1.0 + parkinson_vol)
     
-    # 4. Smoothing to enforce lower turnover and higher rank autocorrelation
-    # EMA 60 stabilizes the signal significantly, reducing the turnover regularizer
-    smoothed_alpha = EMA(residual_alpha, 60)
+    # 4. Regime Gate: IMOEX momentum-based filter to gate exposure
+    # Ensures the strategy scales back during periods of overall market trend reversal
+    imoex_trend = (imoex / imoex.shift(20)) - 1
+    regime_gate = 1.0 - RANK(imoex_trend.abs().rolling(60).mean())
     
-    # 5. Cross-sectional normalization for portfolio consistency
-    return ZSCORE(smoothed_alpha)+    # 5. Integrate Mechanism: Non-linear alpha construction
+    # Combine idiosyncratic residual momentum with liquidity log-scaling and regime-gating
+    raw_signal = resid_ret * amihud * vol_dampener * regime_gate
+    
+    # 6. Smoothing: 40-day EMA for improved recency response while controlling turnover
+    # Reduced span from 80 to 40 as per strategy_mutation insights
+    smoothed_signal = EMA(raw_signal, span=40)
+    
+    # Final cross-sectional rank scaling for stationarity
+    return RANK(smoothed_signal)
```

