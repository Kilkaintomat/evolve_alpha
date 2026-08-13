# Фактор `c4e2818e` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context inputs for liquidity and macro analysis
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Calculate Amihud liquidity shock: absolute return normalized by turnover value
    # This captures the price impact per unit of trading volume (higher = more illiquid)
    amihud = ret.abs() / (val + 1e-9)

    # 2. Beta-residualize the liquidity metric
    # Estimate beta of liquidity to market returns using 250-day window and remove market-wide liquidity shocks
    # This focuses the alpha on idiosyncratic liquidity frictions
    beta_liq = REGBETA(amihud, mkt_ret, 250)
    resid_liq = amihud - beta_liq.shift(1) * mkt_ret

    # 3. Macro regime conditioning: RUONIA trend
    # Condition the liquidity alpha by the rolling 60-day direction of interest rates
    # This allows the factor to capture regime-specific risk premia
    ruonia_trend = ruonia.pct_change(60)
    conditioned_alpha = resid_liq * ruonia_trend

    # 4. Smooth the alpha with a longer decay window to improve signal persistence
    # DECAYLINEAR(60) reduces high-frequency rank flipping and lowers annual turnover
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)

    # 5. Return cross-sectional rank for stable long-short book construction
    # RANK ensures the factor is distributionally neutral and robust for portfolio projection
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.6536 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.6222 | она же до штрафа за оборот |
| `rank_ic` | -0.0062 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.0188 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1402 | RankICIR на окне допуска |
| `sharpe_val` | +0.7438 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7784 | Calmar там же |
| `mdd_val` | +0.4423 | максимальная просадка там же |
| `b2_sharpe` | +0.7446 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1167 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0518 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.5750 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9789 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9931 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`8c375afa`; explore=`cd6c843f`; inspirations=`598c0f6a`, `e8386fe8`

## Why this mutation
Combining microstructure liquidity signals with regime-aware macro conditioning to reduce style crowding while maintaining signal persistence. By replacing raw price slope with an Amihud-based liquidity residual, we move away from saturated momentum strategies and toward idiosyncratic microstructure anomalies.

## Insights used
- [mechanism_shift][beneficial][high]
- [strategy_mutation][fragile][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Implemented a residualized liquidity metric using Amihud (abs_ret / value) normalized by market beta to isolate idiosyncratic liquidity shocks.** — Residualizing against market returns removes beta-driven liquidity fluctuations, focusing the factor on company-specific microstructure frictions which are less crowded than raw momentum.
2. **Introduced a regime-conditioning multiplier based on the rolling trend of RUONIA (risk-free rate proxy).** — Liquidity risk premia are often regime-dependent; scaling the alpha by the macro environment helps the factor adapt to shifting market conditions and improves IC stability.
3. **Applied a 60-bar DECAYLINEAR smoothing to the final alpha signal to improve autocorrelation.** — Increasing the smoothing window reduces high-frequency noise and lowers total book turnover, directly mitigating the heavy turnover regularizer penalizing shorter-term signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c4e2818e` | 3 | evolved | -4.6536 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8c375afa` | 1 | seed | -0.6003 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8c375afa.py
+++ child/c4e2818e.py
@@ -1,11 +1,34 @@
-"""GTJA #116: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(c, 20)+    # Extract pricing and context inputs for liquidity and macro analysis
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ruonia = panel['ruonia'].unstack('secid')
+
+    # 1. Calculate Amihud liquidity shock: absolute return normalized by turnover value
+    # This captures the price impact per unit of trading volume (higher = more illiquid)
+    amihud = ret.abs() / (val + 1e-9)
+
+    # 2. Beta-residualize the liquidity metric
+    # Estimate beta of liquidity to market returns using 250-day window and remove market-wide liquidity shocks
+    # This focuses the alpha on idiosyncratic liquidity frictions
+    beta_liq = REGBETA(amihud, mkt_ret, 250)
+    resid_liq = amihud - beta_liq.shift(1) * mkt_ret
+
+    # 3. Macro regime conditioning: RUONIA trend
+    # Condition the liquidity alpha by the rolling 60-day direction of interest rates
+    # This allows the factor to capture regime-specific risk premia
+    ruonia_trend = ruonia.pct_change(60)
+    conditioned_alpha = resid_liq * ruonia_trend
+
+    # 4. Smooth the alpha with a longer decay window to improve signal persistence
+    # DECAYLINEAR(60) reduces high-frequency rank flipping and lowers annual turnover
+    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)
+
+    # 5. Return cross-sectional rank for stable long-short book construction
+    # RANK ensures the factor is distributionally neutral and robust for portfolio projection
+    return RANK(smoothed_alpha)
```

