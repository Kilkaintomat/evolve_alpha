# Фактор `923f752d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed FX trend for regime stability
    # Using EMA of log-differences provides fluid regime bias
    fx_trend = EMA(np.log(usdrub).diff(1), 60)

    # 2. Residual Momentum: 20-day decay-weighted momentum (faster response)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Using DECAYLINEAR to emphasize recent performance without excessive lag
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 20) + 1e-9), 20)

    # 3. Volatility Dampener: Parkinson range for stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 60) + 1e-9)

    # 4. Microstructure: Amihud liquidity shock
    # Captures idiosyncratic liquidity conditions beyond price
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    liq_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 252)) - 1.0

    # 5. Composite signal construction
    # Blend momentum and liquidity shocks, scaled by FX regime and volatility
    raw_signal = (0.5 * trend - 0.3 * liq_shock) * vol_dampener * np.tanh(fx_trend * 100)

    # 6. Final cross-sectional ranking
    # RANK ensures stability across the cross-section
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2433 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7747 | она же до штрафа за оборот |
| `rank_ic` | +0.0077 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6230 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1346 | RankICIR на окне допуска |
| `sharpe_val` | +0.7151 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8623 | Calmar там же |
| `mdd_val` | +0.3320 | максимальная просадка там же |
| `b2_sharpe` | +1.5499 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1888 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0063 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +212.5513 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4813 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9978 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6e337585`; explore=`d2c0c9c6`; inspirations=`513bb5ac`, `a9bb2c51`

## Why this mutation
The current model suffers from excessive signal lag due to a 45-day EMA. I am replacing the static EMA-based trend with a faster 20-day decay-weighted momentum oscillator and introducing a volatility-normalized Amihud shock to replace the redundant pressure component. These changes aim to improve the IC decay horizon and enhance the responsiveness of the alpha factor to short-term reversals and liquidity shocks.

## Insights used
- strategy_mutation[harmful][high]
- strategy_mutation[beneficial][high]
- threshold_tuning[rigid][medium]

## Concrete changes from the parent
1. **Replaced the 45-day EMA with a 20-day DECAYLINEAR momentum oscillator.** — The 45-day EMA induced excessive lag and high autonomy; reducing the window and switching to linear decay allows the model to capture short-term regime changes more effectively.
2. **Integrated an Amihud liquidity shock component using a 252-day rolling mean.** — Replacing static pressure measures with a liquidity shock component diversifies the signal source beyond price-based momentum, reducing dependence on crowded residual-momentum styles.
3. **Adjusted macro-conditioning to a more responsive EMA-based FX change.** — Switching from a binary pct_change to a smoothed EMA of daily log-changes provides a more fluid transition, reducing the abruptness of signals and improving consistency across regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `923f752d` | 35 | evolved | +0.2433 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6e337585` | 30 | evolved | +1.8965 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `773a55ab` | 24 | evolved | +2.7176 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d824a586` | 9 | evolved | +2.4050 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9e17db4e` | 8 | evolved | +1.4151 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6e337585.py
+++ child/923f752d.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA
+from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing.
+    # Unstacking primitives for vector processing across the security universe
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
@@ -13,31 +13,29 @@
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Macro-Conditioning: Smoothed FX trend for regime stability.
-    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
-    usd_regime = np.tanh(usd_smooth * 500)
+    # 1. Macro-Conditioning: Smoothed FX trend for regime stability
+    # Using EMA of log-differences provides fluid regime bias
+    fx_trend = EMA(np.log(usdrub).diff(1), 60)
 
-    # 2. Risk Control: 63-day Parkinson volatility to scale exposure.
+    # 2. Residual Momentum: 20-day decay-weighted momentum (faster response)
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    # Using DECAYLINEAR to emphasize recent performance without excessive lag
+    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 20) + 1e-9), 20)
+
+    # 3. Volatility Dampener: Parkinson range for stability
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)
+    vol_dampener = 1.0 / (EMA(park, 60) + 1e-9)
 
-    # 3. Residual Trend: Using decay-linear to prioritize persistence.
-    beta = REGBETA(ret, mkt_ret, 252).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126) * usd_regime
+    # 4. Microstructure: Amihud liquidity shock
+    # Captures idiosyncratic liquidity conditions beyond price
+    amihud = (res_ret.abs() / v.replace(0, 1e-9))
+    liq_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 252)) - 1.0
 
-    # 4. Abnormal Liquidity and Volume factors.
-    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
-    liq_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 252)) - 1.0
-    vol_conc = (v / TS_MEAN(v.fillna(method='ffill'), 20))
+    # 5. Composite signal construction
+    # Blend momentum and liquidity shocks, scaled by FX regime and volatility
+    raw_signal = (0.5 * trend - 0.3 * liq_shock) * vol_dampener * np.tanh(fx_trend * 100)
 
-    # 5. Non-linear Interaction: Captures liquidity shocks reinforced by volume.
-    # Interaction term helps distinguish signal from random noise.
-    liq_volume_interact = liq_shock * vol_conc
-
-    # 6. Composite Signal: Combine trend with interaction term.
-    raw_signal = (0.6 * trend - 0.4 * liq_volume_interact) * vol_dampener
-
-    # 7. Final ranking with DECAYLINEAR smoothing to reduce turnover.
-    # Smoothing the raw signal improves autocorrelation and reduces regularizer penalty.
-    return RANK(DECAYLINEAR(raw_signal, 10))+    # 6. Final cross-sectional ranking
+    # RANK ensures stability across the cross-section
+    return RANK(raw_signal)
```

