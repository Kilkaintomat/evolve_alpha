# Фактор `d943fb69` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-condition: USDRUB volatility as a regime proxy
    # We use this to scale the whole signal, dampening activity during FX-driven shocks
    fx_vol = usdrub.pct_change().rolling(20).std()
    regime_filter = 1.0 / (fx_vol + 1e-6)
    
    # 2. Trend Quality: R-squared of price over 60 days
    # High R-squared indicates persistent trends, less noisy than simple returns
    trend_q = RSQUARE_T(c, 60)
    
    # 3. Structural Momentum: 60-day returns, trend-weighted
    # Using 60-day window to reduce turnover and focus on slow-diffusion alpha
    mom = (c / c.shift(60) - 1.0) * trend_q
    
    # 4. Liquidity weighting to ensure we only trade deep names
    # Use 60-day average ruble volume
    liq = TS_MEAN(v, 60)
    
    # 5. Combined Signal
    # Normalize components cross-sectionally to ensure equal contribution
    signal = RANK(mom) * RANK(liq) * regime_filter
    
    # 6. Final smoothing to reduce transaction costs
    # Horizon is set to 60 days to match the momentum window and reduce turnover
    return DECAYLINEAR(signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5422 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5620 | она же до штрафа за оборот |
| `rank_ic` | +0.0156 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9192 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2017 | RankICIR на окне допуска |
| `sharpe_val` | +0.1368 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4065 | Calmar там же |
| `mdd_val` | +0.3724 | максимальная просадка там же |
| `b2_sharpe` | +0.7762 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1121 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0695 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.9089 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d6dca84c`; explore=`9f790892`; inspirations=`8fefb0b8`, `fa22de3e`

## Why this mutation
The existing momentum-gap reversal mechanism suffers from high clone correlation (style_max_corr=0.896) and turnover issues. I am introducing a macro-conditioned regime-filter using USDRUB volatility and a path-quality filter (Trend R-squared) to differentiate the alpha from standard momentum, shifting focus to regime-sensitive capital flows.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [policy_bias][beneficial][low]

## Concrete changes from the parent
1. **Introduced a regime-filter by normalizing momentum signals by the 20-day trailing volatility of USDRUB.** — MOEX stocks are often highly sensitive to FX shocks. Scaling momentum by USDRUB volatility dampens signals during episodes of high macro-uncertainty, which historically improves the Martin ratio.
2. **Replaced simple momentum with a Trend-R-Squared weighted component.** — Filtering momentum by its linearity (Trend R^2) helps exclude noisy or mean-reverting price action, improving signal quality and potentially lowering style correlation with raw momentum clones.
3. **Increased smoothing windows from 20 to 60 days.** — Extending the window length reduces the frequency of signal reversals and lowers turnover, directly addressing the turnover cost drag identified in the metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d943fb69` | 3 | evolved | +1.5422 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d6dca84c.py
+++ child/d943fb69.py
@@ -1,26 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, EMA
+from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and turnover for liquidity-momentum interaction
-    # Using adj_close for returns and value for liquidity analysis
-    adj_c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Extract panel data
+    c = panel['adj_close'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
     
-    # Calculate daily returns
-    ret = adj_c.pct_change(fill_method=None)
+    # 1. Macro-condition: USDRUB volatility as a regime proxy
+    # We use this to scale the whole signal, dampening activity during FX-driven shocks
+    fx_vol = usdrub.pct_change().rolling(20).std()
+    regime_filter = 1.0 / (fx_vol + 1e-6)
     
-    # Calculate Amihud-style liquidity proxy: daily absolute return per ruble turnover
-    # Lower value means higher liquidity, implying less price impact for same trades
-    amihud = ret.abs() / (val + 1e-6)
+    # 2. Trend Quality: R-squared of price over 60 days
+    # High R-squared indicates persistent trends, less noisy than simple returns
+    trend_q = RSQUARE_T(c, 60)
     
-    # Create a 20-day momentum signal adjusted by liquidity
-    # We want to favor momentum that is not just driven by illiquidity spikes
-    # Using EMA as a faster-responding base than simple mean
-    mom = EMA(ret, 20)
-    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9)
+    # 3. Structural Momentum: 60-day returns, trend-weighted
+    # Using 60-day window to reduce turnover and focus on slow-diffusion alpha
+    mom = (c / c.shift(60) - 1.0) * trend_q
     
-    # Apply DECAYLINEAR to smooth the factor and reduce high-frequency turnover
-    # 40-day horizon matches observed informational persistence
-    return DECAYLINEAR(liq_adj_mom, 40)+    # 4. Liquidity weighting to ensure we only trade deep names
+    # Use 60-day average ruble volume
+    liq = TS_MEAN(v, 60)
+    
+    # 5. Combined Signal
+    # Normalize components cross-sectionally to ensure equal contribution
+    signal = RANK(mom) * RANK(liq) * regime_filter
+    
+    # 6. Final smoothing to reduce transaction costs
+    # Horizon is set to 60 days to match the momentum window and reduce turnover
+    return DECAYLINEAR(signal, 60)
```

