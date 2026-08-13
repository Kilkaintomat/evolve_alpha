# Фактор `fc6242a1` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: VWAP divergence smoothed to filter noise
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0)
    
    # 2. Residual Momentum: Idiosyncratic component with long-horizon decay
    # Using 252-day decay for persistence and lower churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 3. Enhanced Macro-tilt: Combine USDRUB and BRENT regime indicators
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    brent_mom = DECAYLINEAR(brent / brent.shift(1) - 1.0, 60)
    regime_adj = (1.0 / (fx_vol + 1e-6)) * (1.0 + brent_mom)

    # 4. Integrate momentum and microstructure
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 5. Continuous Liquidity Weighting: Replace binary filter with sigmoid-based weight
    # Using rank-based median to ensure liquidity alignment
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_rank = RANK(amihud)
    liq_weight = 1.0 / (1.0 + np.exp(10 * (liq_rank - 0.5)))
    
    # 6. Final Signal Construction: Scale by liquidity and ZSCORE
    # Using EMA for smoothing to further reduce rank-churn
    final_signal = EMA(raw_signal * liq_weight, 5)
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5158 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6728 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9301 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1367 | RankICIR на окне допуска |
| `sharpe_val` | +0.1914 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4900 | Calmar там же |
| `mdd_val` | +0.3350 | максимальная просадка там же |
| `b2_sharpe` | +0.3252 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0403 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0911 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.7951 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9438 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9766 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e6e8cf89`; explore=`d19b26f9`; inspirations=`b8eb7054`, `35f2aa02`

## Why this mutation
This mutation stabilizes the signal by replacing the binary Amihud filter with a smoother, cross-sectional weighting function and integrating BRENT oil returns to improve macro-regime adaptability. These changes directly address the high signal turnover and recency-weighted Martin ratio issues identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (169.9) is eroding fitness. Current autocorr (0.472) is too low for a momentum-based signal. Increase decay windows or add a smoothing EMA to stabilize signal churn.
- [strategy_mutation][beneficial][high]: The macro-tilt uses USDRUB volatility; however, the model ignores BRENT oil prices which are structurally linked to the Russian market. Integrate BRENT price-relative momentum to improve regime adaptability.
- [strategy_mutation][beneficial][medium]: The Amihud liquidity filter is binary-ranked. Consider an exponential interaction between liquidity and momentum to ensure that alpha capture is prioritized in the most liquid names during high-volatility regimes.

## Concrete changes from the parent
1. **Replaced binary Amihud filter with a continuous sigmoid-based liquidity weight to dampen ranking churn.** — Binary filters create abrupt entry/exit signals that increase turnover. A continuous weighting allows for smoother asset allocation and better management of position churn.
2. **Integrated BRENT price momentum into the macro-tilt regime adjustment.** — Since the economy is structurally linked to oil prices, incorporating BRENT returns provides a more robust regime-adaptive signal than USDRUB volatility alone.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fc6242a1` | 18 | evolved | +2.5158 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e6e8cf89.py
+++ child/fc6242a1.py
@@ -7,41 +7,36 @@
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
     # 1. Microstructure: VWAP divergence smoothed to filter noise
     vwap_divergence = ((close / (vwap + 1e-6)) - 1.0)
     
-    # 2. Path-Quality: Parkinson range volatility normalized by trend R^2
-    # Parkinson range captures intraday vol more accurately than return-based std
-    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
-    vol_proxy = EMA(parkinson, 120)
-    
-    # 3. Residual Momentum: Idiosyncratic component with long-horizon decay
-    # 180-day decay window enforces persistence and reduces churn
+    # 2. Residual Momentum: Idiosyncratic component with long-horizon decay
+    # Using 252-day decay for persistence and lower churn
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 180)
+    momentum = DECAYLINEAR(resid_ret, 252)
 
-    # 4. Macro-tilt: Normalize by USDRUB volatility to adjust for regimes
-    # This reduces style correlation by conditioning on macro-risk
+    # 3. Enhanced Macro-tilt: Combine USDRUB and BRENT regime indicators
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-6)
+    brent_mom = DECAYLINEAR(brent / brent.shift(1) - 1.0, 60)
+    regime_adj = (1.0 / (fx_vol + 1e-6)) * (1.0 + brent_mom)
 
-    # 5. Integrate momentum and microstructure
-    # Momentum is the primary driver, divergence is the microstructure adjustment
+    # 4. Integrate momentum and microstructure
     raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
     
-    # 6. Quality Filter: AMI-HUD based liquidity filter
-    # Rank-based filter ensures we only trade the most liquid, tradable assets
+    # 5. Continuous Liquidity Weighting: Replace binary filter with sigmoid-based weight
+    # Using rank-based median to ensure liquidity alignment
     amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
-    liq_filter = 1.0 - RANK(amihud)
+    liq_rank = RANK(amihud)
+    liq_weight = 1.0 / (1.0 + np.exp(10 * (liq_rank - 0.5)))
     
-    # 7. Final Normalization: Scale by vol and ZSCORE
-    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
-    return ZSCORE(scaled_signal)+    # 6. Final Signal Construction: Scale by liquidity and ZSCORE
+    # Using EMA for smoothing to further reduce rank-churn
+    final_signal = EMA(raw_signal * liq_weight, 5)
+    return ZSCORE(final_signal)
```

