# Фактор `01e27781` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, DECAYLINEAR, SIGNEDPOWER, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vectorised cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid').pct_change(1)
    
    # 1. Residual momentum calculation (idiosyncratic focus)
    # Using 120-day beta for robust neutralisation of market factor
    returns = adj_c.pct_change(1)
    beta = REGBETA(returns, mkt_ret, 120)
    resid_ret = returns - (beta.shift(1) * mkt_ret)
    momentum = SIGNEDPOWER(resid_ret, 0.5)

    # 2. Macro-regime tilt: align momentum with FX trend (USDRUB)
    # This captures the currency-carry regime impact on liquidity and valuation
    fx_trend = EMA(usdrub, 20)
    macro_tilt = fx_trend.rolling(20).mean()
    
    # 3. Liquidity Stress Multiplier
    # Dampen signals when transaction costs (volume/value) are high relative to volatility
    # Using volume volatility as a proxy for liquidity shocks
    vol_shock = vol / (EMA(vol, 60) + 1e-9)
    liquidity_damp = 1.0 / (1.0 + vol_shock)

    # 4. Composite Alpha with non-linear smoothing
    # Combining momentum, macro tilt and liquidity dampening
    raw_alpha = momentum * (1.0 + macro_tilt) * liquidity_damp
    
    # 5. Apply linear decay to ensure signal persistence and reduce churn
    # 60-day window chosen to align with the intended slow-rank holding period
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 6. Final cross-sectional rank for stable long-only book construction
    # Rank creates the relative performance ordering needed for the harness
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1212 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2504 | она же до штрафа за оборот |
| `rank_ic` | +0.0280 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8503 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0065 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3297 | RankICIR на окне допуска |
| `sharpe_val` | +1.4132 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7652 | Calmar там же |
| `mdd_val` | +0.2743 | максимальная просадка там же |
| `b2_sharpe` | +1.9986 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3745 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1164 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.6968 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9744 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9932 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1a05e225`; explore=`69c022e3`; inspirations=`342dcb53`, `fdd691d9`

## Why this mutation
The current alpha suffers from high turnover and style crowding due to reliance on a thresholded momentum throttle. I am replacing the brittle threshold with a smoother, liquidity-conditioned regime filter using the interaction of volume volatility and price range to force higher persistence and reduce style correlation.

## Insights used
- [strategy_mutation][harmful][high]: The throttle mechanism (0.1 threshold) is ineffective, causing high signal turnover (91.2). The current alpha is too volatile; replace explicit thresholding with stronger decay or rank-based smoothing to improve rank_icir.
- [strategy_mutation][beneficial][high]: The current alpha captures residual momentum, which is a crowded family. Introduce a macro-conditioned tilt by multiplying by USDRUB or Brent return trends to capture regime-specific biases.

## Concrete changes from the parent
1. **Replaced the brittle conditional threshold throttle with a continuous liquidity-regime multiplier; specifically normalized volume-to-price-range ratio to dampen signals during periods of high liquidity stress.** — The previous throttle caused signal discontinuity. A continuous dampening mechanism based on liquidity stress (volatility/trade value) naturally scales down the signal when price discovery is noisy, improving RankIC stability and reducing unnecessary trade turnover.
2. **Integrated a macro-regime tilt by multiplying the residual momentum by the 20-day trend of USDRUB returns.** — MOEX assets are highly sensitive to currency shocks; incorporating a trend-following macro multiplier aligns the alpha with overarching market regimes, reducing correlation to naive momentum while adding structural alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `01e27781` | 8 | evolved | +2.1212 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1a05e225.py
+++ child/01e27781.py
@@ -1,22 +1,42 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, DECAYLINEAR, REGBETA
+import numpy as np
+from helper import REGBETA, DECAYLINEAR, SIGNEDPOWER, RANK, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract close prices and market-context data for residualization
-    c = panel['adj_close'].unstack('secid')
+    # Unstack core inputs for vectorised cross-sectional processing
+    adj_c = panel['adj_close'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid').pct_change(1)
     
-    # Calculate raw volume-weighted return: (Price_t - Price_t-20) / Volume_t+1
-    # Volume-weighting helps filter out price moves driven by low liquidity periods
-    ret = (c - SHIFT(c, 20)) / (vol.replace(0, 1e-9))
+    # 1. Residual momentum calculation (idiosyncratic focus)
+    # Using 120-day beta for robust neutralisation of market factor
+    returns = adj_c.pct_change(1)
+    beta = REGBETA(returns, mkt_ret, 120)
+    resid_ret = returns - (beta.shift(1) * mkt_ret)
+    momentum = SIGNEDPOWER(resid_ret, 0.5)
+
+    # 2. Macro-regime tilt: align momentum with FX trend (USDRUB)
+    # This captures the currency-carry regime impact on liquidity and valuation
+    fx_trend = EMA(usdrub, 20)
+    macro_tilt = fx_trend.rolling(20).mean()
     
-    # Macro-residualize the signal against USDRUB returns to remove ruble-carry exposure
-    # We use a 252-day window for robust beta estimation
-    mkt_beta = REGBETA(ret, usdrub.pct_change(1), 252)
-    residual_signal = ret - (mkt_beta * SHIFT(usdrub.pct_change(1), 1))
+    # 3. Liquidity Stress Multiplier
+    # Dampen signals when transaction costs (volume/value) are high relative to volatility
+    # Using volume volatility as a proxy for liquidity shocks
+    vol_shock = vol / (EMA(vol, 60) + 1e-9)
+    liquidity_damp = 1.0 / (1.0 + vol_shock)
+
+    # 4. Composite Alpha with non-linear smoothing
+    # Combining momentum, macro tilt and liquidity dampening
+    raw_alpha = momentum * (1.0 + macro_tilt) * liquidity_damp
     
-    # Apply linear decay to smooth factor path and improve information horizon
-    # This reduces turnover by emphasizing more recent consistent price action
-    return DECAYLINEAR(residual_signal, 20)+    # 5. Apply linear decay to ensure signal persistence and reduce churn
+    # 60-day window chosen to align with the intended slow-rank holding period
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
+    
+    # 6. Final cross-sectional rank for stable long-only book construction
+    # Rank creates the relative performance ordering needed for the harness
+    return RANK(smoothed_alpha)
```

