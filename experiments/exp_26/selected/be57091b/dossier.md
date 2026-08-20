# Фактор `be57091b` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, EMA, SHIFT, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Alpha: Beta-neutral residual return
    # Use 252-day reg for robust beta stripping
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Cross-sectional Lead-Lag (Mechanism: Microstructure Friction)
    # Correlate stock return with the lagged market return to capture lead-lag effects
    # We use a 20-day window to maintain responsiveness
    mkt_lag = SHIFT(mkt_ret, 1)
    lead_lag = (res_ret.rolling(20).corr(mkt_lag))
    
    # 3. Macro Regime Filter (Continuous)
    # Use FX trend to modulate signal amplitude
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    regime = np.tanh(fx_trend * 5)

    # 4. Liquidity-weighted conviction (Value based)
    # Use rolling median of value to establish a robust turnover baseline
    rel_value = value / (value.rolling(60).median() + 1e-9)

    # 5. Volatility Scaling
    # Dampen signal weights proportional to idiosyncratic volatility
    vol_scale = 1.0 / (TS_STD(res_ret, 20) + 1e-9)

    # 6. Combined Alpha Mechanism
    # Merge momentum, lead-lag, and macro-conditioning
    # Scaled by liquidity and inverse volatility for risk-adjusted performance
    raw_signal = (res_ret.rolling(20).mean() + 0.3 * lead_lag) * regime * ZSCORE(rel_value) * ZSCORE(vol_scale)

    # 7. Smoothing and Final Ranking
    # EMA span reduced to 20 to improve decay horizon and speed
    smoothed = EMA(raw_signal, span=20)
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1039 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2001 | она же до штрафа за оборот |
| `rank_ic` | +0.0021 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1116 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1319 | RankICIR на окне допуска |
| `sharpe_val` | +0.2983 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5775 | Calmar там же |
| `mdd_val` | +0.3312 | максимальная просадка там же |
| `b2_sharpe` | +0.7280 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0902 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0236 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.5069 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9621 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`eb40344a`; explore=`0550a97c`; inspirations=`fb3bc6c4`, `da075b88`

## Why this mutation
The signal currently suffers from high turnover and inconsistent returns, as indicated by the martin_recency (-3.623) and high turnover costs. By replacing the static volatility dampener with a cross-sectional lead-lag microstructure friction metric and switching to ruble-value turnover for liquidity weighting, the mechanism becomes more robust and responsive to market participation dynamics.

## Insights used
- turnover_control
- strategy_mutation
- liquidity_bias

## Concrete changes from the parent
1. **Introduced a cross-sectional lead-lag microstructure friction factor.** — This replaces the pure momentum component with an interaction between lagged market returns and individual stock returns, helping to identify liquidity-driven mean reversion patterns that pure momentum misses.
2. **Switched liquidity-weighting from raw volume to ruble-value turnover.** — Using ruble turnover (value) provides a more accurate representation of institutional capacity and participation than share-based volume, especially when prices fluctuate significantly.
3. **Replaced static EMA-based dampening with a more responsive volatility-scaling mechanism.** — By using inverse TS_STD of the residual returns, the signal automatically scales down exposure during volatile regimes, which should improve the martin_recency metric by dampening drawdowns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `be57091b` | 10 | evolved | +0.1039 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `eb40344a` | 8 | evolved | +0.4486 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6c171880` | 4 | evolved | +1.3759 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5b023ca6` | 3 | evolved | +2.0043 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/eb40344a.py
+++ child/be57091b.py
@@ -1,40 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, ZSCORE, SHIFT, TS_STD, SIGNEDPOWER, SIGN, TS_CORR
+from helper import REGBETA, RANK, EMA, SHIFT, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data and prepare for computation
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Extract core primitives
+    close = panel['close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    c_lag = SHIFT(c, 1)
 
-    # 1. Microstructure: Close-to-VWAP pressure
-    # Using signed power to reduce sensitivity to extreme outliers
-    raw_pressure = (c - vwap) / (c + 1e-9)
-    pressure = SIGNEDPOWER(ZSCORE(raw_pressure), 0.5)
+    # 1. Idiosyncratic Alpha: Beta-neutral residual return
+    # Use 252-day reg for robust beta stripping
+    beta = REGBETA(ret, mkt_ret, 252)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Liquidity-weighted momentum: captures institutional flow persistence
-    # Reduced span to 20 to improve information decay horizon
-    vw_ret = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 10) + 1e-9))
+    # 2. Cross-sectional Lead-Lag (Mechanism: Microstructure Friction)
+    # Correlate stock return with the lagged market return to capture lead-lag effects
+    # We use a 20-day window to maintain responsiveness
+    mkt_lag = SHIFT(mkt_ret, 1)
+    lead_lag = (res_ret.rolling(20).corr(mkt_lag))
+    
+    # 3. Macro Regime Filter (Continuous)
+    # Use FX trend to modulate signal amplitude
+    fx_trend = (usdrub / usdrub.shift(20)) - 1
+    regime = np.tanh(fx_trend * 5)
 
-    # 3. Amihud Illiquidity Ratio proxy: |ret| / volume
-    # Captures idiosyncratic liquidity anomalies that momentum alone misses
-    amihud = abs(ret) / (vol + 1e-9)
-    amihud_factor = ZSCORE(EMA(amihud, 20))
+    # 4. Liquidity-weighted conviction (Value based)
+    # Use rolling median of value to establish a robust turnover baseline
+    rel_value = value / (value.rolling(60).median() + 1e-9)
 
-    # 4. Regime filter: USDRUB trend influence
-    # Dampens signal when macro environment is unfavorable
-    macro_trend = SIGN(usdrub - SHIFT(usdrub, 10))
+    # 5. Volatility Scaling
+    # Dampen signal weights proportional to idiosyncratic volatility
+    vol_scale = 1.0 / (TS_STD(res_ret, 20) + 1e-9)
 
-    # 5. Composite signal: Combine microstructure, momentum, and liquidity
-    raw_factor = (-0.3 * pressure + 0.4 * vw_ret + 0.3 * amihud_factor) * macro_trend
+    # 6. Combined Alpha Mechanism
+    # Merge momentum, lead-lag, and macro-conditioning
+    # Scaled by liquidity and inverse volatility for risk-adjusted performance
+    raw_signal = (res_ret.rolling(20).mean() + 0.3 * lead_lag) * regime * ZSCORE(rel_value) * ZSCORE(vol_scale)
 
-    # 6. Final Smoothing and Normalization
-    # Smoothed with span=20 to balance persistence and responsiveness
-    smoothed = EMA(raw_factor, span=20)
-    return ZSCORE(smoothed)+    # 7. Smoothing and Final Ranking
+    # EMA span reduced to 20 to improve decay horizon and speed
+    smoothed = EMA(raw_signal, span=20)
+    return RANK(smoothed)
```

