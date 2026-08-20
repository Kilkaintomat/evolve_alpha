# Фактор `b0c83712` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Residual Return Extraction: Capture idiosyncratic skill
    # Use 63-day REGBETA to be more responsive to shifts than 252-day
    beta = REGBETA(ret, mkt, 63)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Liquidity Adjustment: Amihud-variant using value turnover
    # Standardizing residuals by value minimizes impact of transient volume spikes
    # Adding 1e-9 avoids division errors in thin trading
    amihud_adj = res_ret / (val + 1e-9)

    # 3. Macro Regime Tilt: Incorporate USDRUB/BRENT trends
    # Use 20-day returns of macro factors to capture regime momentum
    macro_tilt = (usdrub.pct_change(20) + brent.pct_change(20))
    
    # 4. Multi-Component Signal Assembly
    # Combine neutralized residual returns with macro correlation shifts
    raw_signal = amihud_adj * (1.0 + macro_tilt)

    # 5. Temporal Smoothing: Apply DECAYLINEAR to prioritize recent information
    # 60 bars captures a moderate trend while reducing noise-driven churn
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Output cross-sectional ranking for long-only book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8136 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9263 | она же до штрафа за оборот |
| `rank_ic` | +0.0247 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0841 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0014 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3325 | RankICIR на окне допуска |
| `sharpe_val` | +1.3833 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5648 | Calmar там же |
| `mdd_val` | +0.3024 | максимальная просадка там же |
| `b2_sharpe` | +1.2666 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2241 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1082 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.0611 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9734 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`d47af0b4`; explore=`2f23d608`; inspirations=`619733cd`, `1628c358`

## Why this mutation
I am introducing a dual-layered mechanism: a residual return signal adjusted for Amihud liquidity alongside a regime-sensitive macro-tilt from USDRUB/Brent trends. This replaces the slow, over-smoothed momentum signal to improve signal responsiveness while maintaining beta-neutrality.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated macro-context (USDRUB, BRENT) as a multiplicative alpha shifter.** — Adding macro-regime information helps differentiate the signal from pure momentum, potentially lowering style_max_corr by capturing cross-sectional reactions to external macro shocks.
2. **Reduced smoothing window and moved to a more granular liquidity adjustment.** — High turnover metrics suggested the previous 120-bar decay was too slow for optimal fitness in the current regime; shrinking the decay window increases sensitivity while maintaining stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b0c83712` | 19 | evolved | +2.8136 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d47af0b4.py
+++ child/b0c83712.py
@@ -1,48 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, DECAYLINEAR, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format for cross-sectional processing
-    # Use adj_close for returns and basic price features
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
+    # Extract core market data for cross-sectional processing
+    adj_c = panel['adj_close'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP divergence using 20-day rolling window to reduce noise
-    div = (c - vw) / (c + 1e-9)
-    pressure = ZSCORE(div.rolling(20, min_periods=5).mean())
+    # 1. Residual Return Extraction: Capture idiosyncratic skill
+    # Use 63-day REGBETA to be more responsive to shifts than 252-day
+    beta = REGBETA(ret, mkt, 63)
+    res_ret = ret - beta.shift(1) * mkt
 
-    # 2. Overnight Alpha: Using log-gap return magnitude
-    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+    # 2. Liquidity Adjustment: Amihud-variant using value turnover
+    # Standardizing residuals by value minimizes impact of transient volume spikes
+    # Adding 1e-9 avoids division errors in thin trading
+    amihud_adj = res_ret / (val + 1e-9)
 
-    # 3. Idiosyncratic Alpha: Beta-neutral residual return
-    # Use 30-day REGBETA for dynamic adaptation to recent market regimes
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 3. Macro Regime Tilt: Incorporate USDRUB/BRENT trends
+    # Use 20-day returns of macro factors to capture regime momentum
+    macro_tilt = (usdrub.pct_change(20) + brent.pct_change(20))
+    
+    # 4. Multi-Component Signal Assembly
+    # Combine neutralized residual returns with macro correlation shifts
+    raw_signal = amihud_adj * (1.0 + macro_tilt)
 
-    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
-    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
-    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+    # 5. Temporal Smoothing: Apply DECAYLINEAR to prioritize recent information
+    # 60 bars captures a moderate trend while reducing noise-driven churn
+    smoothed = DECAYLINEAR(raw_signal, 60)
 
-    # 5. Liquidity Filter: Only trade in liquid regimes to minimize transaction costs
-    # Median ruble turnover of last 60 bars used as a proxy for liquidity
-    liq_filter = (v.rolling(60, min_periods=30).median() > 1e6).astype(float)
-    liq_filter = liq_filter.replace(0, np.nan)
-
-    # 6. Alpha Assembly: Weighted combination with regime conditioning
-    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap) * liq_filter
-    scaled_signal = raw_signal / (vol_dampener + 0.5)
-
-    # 7. Smoothing: 50-day EMA to balance responsiveness and turnover
-    smoothed = EMA(scaled_signal, 50)
-
-    # Final cross-sectional rank for long-only book participation
+    # Output cross-sectional ranking for long-only book construction
     return RANK(smoothed)
```

