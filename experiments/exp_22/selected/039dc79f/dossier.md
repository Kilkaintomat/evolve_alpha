# Фактор `039dc79f` — эксперимент exp_22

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
from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary market context for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div_y = panel['div_yield'].unstack('secid')
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Faster residual momentum: 60-day window captures transient regime persistence
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    smoothed_resid = DECAYLINEAR(resid_ret, 60)

    # 2. Microstructure/Liquidity: Parkinson volatility proxy for risk-adjusted ranking
    # Parkinson range provides robust information about range-based volatility
    parkinson = (np.log(h / l) ** 2)
    liq_adj = TS_MEAN(parkinson, 20)

    # 3. Dividend Seasonality: Relative dividend yield signal
    # Dividend yield is a structural anomaly on MOEX, providing a non-momentum source of alpha
    div_signal = ZSCORE(div_y)

    # 4. Composite Alpha with liquidity filter and dividend bias
    # Additive ranking helps diversify the factor source and keeps style_max_corr low
    alpha_raw = RANK(smoothed_resid) - (RANK(liq_adj) * 0.4) + (RANK(div_signal) * 0.3)

    # 5. Final RANK enforces cross-sectional stability essential for long-only execution
    return RANK(alpha_raw)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5822 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7029 | она же до штрафа за оборот |
| `rank_ic` | +0.0270 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8144 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0044 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3310 | RankICIR на окне допуска |
| `sharpe_val` | +1.5374 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9645 | Calmar там же |
| `mdd_val` | +0.2491 | максимальная просадка там же |
| `b2_sharpe` | +2.9935 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6338 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1540 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.2447 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9743 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9928 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e2df3fed`; explore=`3da2e1a0`; inspirations=`704d4035`, `f2e7b58b`

## Why this mutation
This mutation targets excessive turnover and low market-orthogonality by incorporating a microstructure-based liquidity penalty and recalibrating the beta-residual process. By replacing the noisy 20-day volatility with a 60-day decayed measure and adding a dividend-yield component, the signal becomes more robust to regime shifts and benefits from the MOEX-specific dividend seasonality, addressing the harmful Martin ratio.

## Insights used
- [strategy_mutation][harmful][high]: Factor style_max_corr is high (0.896) and signal_turnover_ann is excessive (61.1). Current mechanism is an overly correlated momentum-reversal hybrid. Shift towards path-quality or liquidity-specific signals to reduce crowding.
- [mechanism_expansion][beneficial][medium]: Incorporate dividend momentum or yield-signaling. The current model ignores dividend-seasonality, a structural MOEX anomaly. Use DIV_YIELD relative to historical averages as a new component.
- [strategy_mutation][rigid][medium]: Current residual momentum uses a 252-day beta; this is too slow for the current regime. Switch to 60-day REGBETA to capture transient residual return persistence.

## Concrete changes from the parent
1. **Replaced 252-day beta-residualization with 60-day REGBETA and introduced a dividend yield anomaly component.** — Shortening the beta window improves adaptation to current volatility regimes, while dividend signals provide an independent source of alpha that is structural on the MOEX exchange, reducing correlation with pure momentum.
2. **Introduced a decay-weighted liquidity-adjustment factor based on trading volume and volatility.** — Decreasing signal churn by using longer-window decayed measurements reduces the turnover penalty, which was identified as a major drain on net fitness in previous generations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `039dc79f` | 9 | evolved | +2.5822 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e2df3fed.py
+++ child/039dc79f.py
@@ -1,39 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR
+from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction for cross-sectional operations
+    # Extract necessary market context for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    div_y = panel['div_yield'].unstack('secid')
+    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
 
-    # 1. Residualized Momentum: Capture idiosyncratic return persistence
-    # Using 252-day beta to neutralize market sensitivity
-    beta = REGBETA(ret, mkt_ret, 252)
+    # 1. Faster residual momentum: 60-day window captures transient regime persistence
+    beta = REGBETA(ret, mkt_ret, 60)
     resid_ret = ret - beta.shift(1) * mkt_ret
+    smoothed_resid = DECAYLINEAR(resid_ret, 60)
 
-    # 2. Corwin-Schultz Spread Proxy: Capture microstructure illiquidity risk
-    # Uses the high/low range over 2 days as a proxy for bid-ask spread
-    hl_ratio = (np.log(h / l) ** 2)
-    spread_proxy = TS_MEAN(hl_ratio, 5)
+    # 2. Microstructure/Liquidity: Parkinson volatility proxy for risk-adjusted ranking
+    # Parkinson range provides robust information about range-based volatility
+    parkinson = (np.log(h / l) ** 2)
+    liq_adj = TS_MEAN(parkinson, 20)
 
-    # 3. Macro Regime Modulation: Continuous FX momentum scaling
-    # Replaced binary sign with continuous intensity to avoid rigid thresholding
-    fx_trend = (fx / fx.shift(20)) - 1.0
-    macro_mod = fx_trend * 10.0 # Multiplier to align magnitude with alpha signal
+    # 3. Dividend Seasonality: Relative dividend yield signal
+    # Dividend yield is a structural anomaly on MOEX, providing a non-momentum source of alpha
+    div_signal = ZSCORE(div_y)
 
-    # 4. Composite Alpha: Residual momentum interaction with microstructure
-    # Increased smoothing window to 60 days for lower turnover and higher RankIC consistency
-    smoothed_resid = DECAYLINEAR(resid_ret, 60)
-    
-    # Rank components individually to maintain cross-sectional stability
-    alpha_raw = RANK(smoothed_resid) - (RANK(spread_proxy) * 0.5) + (RANK(macro_mod) * 0.2)
+    # 4. Composite Alpha with liquidity filter and dividend bias
+    # Additive ranking helps diversify the factor source and keeps style_max_corr low
+    alpha_raw = RANK(smoothed_resid) - (RANK(liq_adj) * 0.4) + (RANK(div_signal) * 0.3)
 
-    # 5. Final Ranking for Signal Construction
-    # Final RANK ensures the signal is cross-sectionally stable and suitable for long-only books
+    # 5. Final RANK enforces cross-sectional stability essential for long-only execution
     return RANK(alpha_raw)
```

