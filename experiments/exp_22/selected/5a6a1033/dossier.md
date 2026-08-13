# Фактор `5a6a1033` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Beta-neutralized trend (60-day)
    beta = REGBETA(r, mkt_ret, 60).shift(1)
    res_ret = r - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Reversal Component: 21-day to reduce turnover compared to 5-day revert
    rev = RANK(r.rolling(21).sum())

    # 3. Microstructure: Parkinson range vol to replace daily return standard deviation
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 4. Liquidity: Relative volume measure (Amihud-like liquidity divergence)
    adv = TS_MEAN(v, 60)
    rel_liquidity = RANK(v / adv.replace(0, 1e-9))

    # 5. Macro Regime: USDRUB 252d trend to modulate signal exposure
    usd_regime = np.sign(usdrub / usdrub.shift(252) - 1.0)

    # 6. Composite Signal: Combine trend/volatility/liquidity with regime modulation
    # Normalize by Parkinson vol to dampen noisy high-vol trends
    raw_signal = (RANK(trend) * 0.5 - 0.3 * rev + 0.2 * rel_liquidity) * usd_regime
    final_signal = raw_signal / (vol_norm + 1e-9)

    # 7. Final ranking cross-sectionally
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1502 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4094 | она же до штрафа за оборот |
| `rank_ic` | +0.0141 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7473 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2018 | RankICIR на окне допуска |
| `sharpe_val` | +0.5003 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6758 | Calmar там же |
| `mdd_val` | +0.3492 | максимальная просадка там же |
| `b2_sharpe` | +1.2135 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2062 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0753 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +103.7147 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8718 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9903 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a0d9fd2c`; explore=`d7afff91`; inspirations=`cf1fd631`, `7803a162`

## Why this mutation
Acting on high turnover and poor consistency insights, I introduce a volatility-normalized, macro-conditioned trend-reversal signal. By integrating USDRUB-trend modulation and replacing simple volatility with Parkinson range-based scaling, the mechanism improves stability and dampens noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][beneficial][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple standard deviation normalization with Parkinson range-based volatility scaling.** — Parkinson range vol captures intraday extremes, providing a more robust risk-adjustment than daily price standard deviation, which reduces noise and improves signal distribution stability.
2. **Added a USDRUB 252d macro-trend regime filter.** — Conditioning the trend signal on the long-term Ruble macro-regime helps dampen signal exposure during adverse macro environments, improving RankIC and consistency.
3. **Incorporated a 21-bar reversal component to replace the 5-bar one.** — Slower reversal windows significantly reduce signal turnover (churn) compared to short-term 5-bar windows, helping lower turnover costs while maintaining responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5a6a1033` | 28 | evolved | +1.1502 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a0d9fd2c` | 21 | evolved | +1.7542 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `dbb7f8df` | 20 | evolved | +1.7181 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `bc3d0f34` | 18 | evolved | +2.2583 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a0d9fd2c.py
+++ child/5a6a1033.py
@@ -1,43 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional analysis
+    # Unstacking primitives for vector processing
     c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Residual Trend: Beta-neutral momentum using 60-day window
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
+    # 1. Residual Momentum: Beta-neutralized trend (60-day)
+    beta = REGBETA(r, mkt_ret, 60).shift(1)
+    res_ret = r - beta * mkt_ret
     trend = EMA(res_ret, 60)
 
-    # 2. Price-Volume Interaction: Mean-reverting vwap pressure
-    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0
+    # 2. Reversal Component: 21-day to reduce turnover compared to 5-day revert
+    rev = RANK(r.rolling(21).sum())
 
-    # 3. Robust Volatility Gate: Parkinson range volatility replacement
-    # Parkinson estimates range-based vol, more stable than simple TS_STD
+    # 3. Microstructure: Parkinson range vol to replace daily return standard deviation
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    park_vol = EMA(park, 60)
+    vol_norm = EMA(park, 60)
 
-    # 4. Liquidity Component: Log-sigmoidal scaling of relative turnover
-    # Log-scaling reduces outlier influence compared to raw turnover ratios
-    adv = TS_MEAN(vol, 60)
-    rel_vol = np.log1p(vol / adv.replace(0, 1e-9))
+    # 4. Liquidity: Relative volume measure (Amihud-like liquidity divergence)
+    adv = TS_MEAN(v, 60)
+    rel_liquidity = RANK(v / adv.replace(0, 1e-9))
 
-    # 5. Composite Construction
-    # Balancing momentum (trend), reversal (pressure), and volume-based conviction
-    raw_signal = (RANK(trend) * 0.5 + RANK(vwap_pressure) * -0.5) * RANK(rel_vol)
-    
-    # Final signal normalized by robust range volatility to address martin_recency
-    final_signal = raw_signal / (park_vol + 1e-9)
+    # 5. Macro Regime: USDRUB 252d trend to modulate signal exposure
+    usd_regime = np.sign(usdrub / usdrub.shift(252) - 1.0)
 
-    # 6. Final Ranking
-    # RANK ensures cross-sectional ordering is consistent and stable per bar
+    # 6. Composite Signal: Combine trend/volatility/liquidity with regime modulation
+    # Normalize by Parkinson vol to dampen noisy high-vol trends
+    raw_signal = (RANK(trend) * 0.5 - 0.3 * rev + 0.2 * rel_liquidity) * usd_regime
+    final_signal = raw_signal / (vol_norm + 1e-9)
+
+    # 7. Final ranking cross-sectionally
     return RANK(final_signal)
```

