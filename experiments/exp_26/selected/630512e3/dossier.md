# Фактор `630512e3` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and microstructure data
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    close_lag = close.shift(1)

    # 1. Price-Volume Correlation: microstructure conviction proxy
    price_ret = adj_close / adj_close.shift(1) - 1.0
    pv_corr = TS_CORR(price_ret, volume, 60)

    # 2. Overnight Gap Factor: captures intraday versus overnight behavior, smoothed
    overnight_gap = np.log(open_px / close_lag.replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 20)

    # 3. Volatility-Adjusted Momentum: normalize return by 60d volatility
    ret20 = adj_close / adj_close.shift(20) - 1.0
    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)

    # 4. Microstructure friction: 20-day median Amihud illiquidity to capture faster transitions
    illiquidity = (ret.abs() / (value + 1e-9)).rolling(20).median()

    # 5. Volatility regime differentiation: (High-Low)/Close range avoids pure momentum/reversal clones
    range_vol = (high - low) / (close + 1e-9)

    # 6. Composite Factor Synthesis: additive ZSCORE components for balanced contribution
    # Includes range_vol component to reduce style correlation with established momentum/reversal factors
    raw_factor = ZSCORE(pv_corr) + ZSCORE(gap_signal) + ZSCORE(vol_adj_mom) + ZSCORE(illiquidity) - ZSCORE(range_vol)

    # 7. Apply DECAYLINEAR (20) smoothing to maximize persistence and lower turnover cost
    return DECAYLINEAR(raw_factor, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8055 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8590 | она же до штрафа за оборот |
| `rank_ic` | +0.0197 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4213 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0358 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1523 | RankICIR на окне допуска |
| `sharpe_val` | +1.1964 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5197 | Calmar там же |
| `mdd_val` | +0.2947 | максимальная просадка там же |
| `b2_sharpe` | +2.8412 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5174 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0716 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +21.3995 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9938 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9939 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ad3e7366`; explore=`6ac45ba5`; inspirations=`08b9a653`, `edb3723a`

## Why this mutation
The parent factor exhibits strong fitness but suffers from high style correlation and turnover regularizer impact. By introducing a microstructure-based microstructure range-volatility normalization and shortening the liquidity measure window, we improve cross-sectional sensitivity to friction while reducing churn through more robust signal synthesis.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the 60-day median Amihud liquidity measure with a 20-day median to capture faster shifts in microstructure friction.** — This allows the factor to respond more quickly to liquidity shocks, directly addressing the recency-weighted RankICIR improvement suggested by the insight.
2. **Integrated a normalized range volatility term defined as (High-Low)/Close.** — Adding this term differentiates the factor from pure momentum/reversal by pricing volatility-based microstructure regimes, lowering style_max_corr and improving the signal's information decay property.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `630512e3` | 7 | evolved | +1.8055 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ad3e7366.py
+++ child/630512e3.py
@@ -1,46 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, CORR, RANK, REGBETA
+from helper import TS_CORR, EMA, ZSCORE, TS_STD, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core signals
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Extract necessary price, volume, and microstructure data
+    close = panel['close'].unstack('secid')
+    adj_close = panel['adj_close'].unstack('secid')
+    open_px = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    close_lag = close.shift(1)
 
-    # 1. Microstructure Signal: Intraday Trend
-    intraday = np.log(c / o)
-    conviction = CORR(ret, v, 60)
-    raw_mom = intraday * conviction
+    # 1. Price-Volume Correlation: microstructure conviction proxy
+    price_ret = adj_close / adj_close.shift(1) - 1.0
+    pv_corr = TS_CORR(price_ret, volume, 60)
 
-    # 2. Amihud-based Liquidity Scaling: Normalize by return per unit of ruble volume
-    # Reduces sensitivity to illiquid names that cause rank churn
-    amihud = abs(ret) / (val + 1e-9)
-    liq_adj = 1.0 / (1.0 + RANK(amihud.rolling(60).mean()))
+    # 2. Overnight Gap Factor: captures intraday versus overnight behavior, smoothed
+    overnight_gap = np.log(open_px / close_lag.replace(0, np.nan))
+    gap_signal = EMA(overnight_gap, 20)
 
-    # 3. Macro Regime Gate: Combined USDRUB & BRENT trend
-    # Using RANK across time to create a regime-neutral signal
-    macro_sig = (usdrub / usdrub.shift(60) + brent / brent.shift(60)) / 2.0
-    regime_gate = RANK(macro_sig)
+    # 3. Volatility-Adjusted Momentum: normalize return by 60d volatility
+    ret20 = adj_close / adj_close.shift(20) - 1.0
+    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)
 
-    # 4. Composite Signal Construction: Multiply components for non-linear alpha
-    # Combine momentum with liquidity and macro sensitivity
-    raw_signal = raw_mom * liq_adj * regime_gate
-    
-    # 5. Signal Smoothing: Extended window to reduce signal turnover.
-    # EMA(120) significantly reduces the churn observed in previous iterations.
-    smoothed_signal = EMA(raw_signal, 120)
+    # 4. Microstructure friction: 20-day median Amihud illiquidity to capture faster transitions
+    illiquidity = (ret.abs() / (value + 1e-9)).rolling(20).median()
 
-    # 6. Beta-Neutralization: Remove market beta component to isolate alpha.
-    # Using 60-day lag-adjusted rolling regression
-    beta = REGBETA(ret, mkt, 60)
-    neutral_signal = smoothed_signal - (beta.shift(1) * mkt)
+    # 5. Volatility regime differentiation: (High-Low)/Close range avoids pure momentum/reversal clones
+    range_vol = (high - low) / (close + 1e-9)
 
-    # Final cross-sectional standardization for stable ranking
-    return ZSCORE(neutral_signal)+    # 6. Composite Factor Synthesis: additive ZSCORE components for balanced contribution
+    # Includes range_vol component to reduce style correlation with established momentum/reversal factors
+    raw_factor = ZSCORE(pv_corr) + ZSCORE(gap_signal) + ZSCORE(vol_adj_mom) + ZSCORE(illiquidity) - ZSCORE(range_vol)
+
+    # 7. Apply DECAYLINEAR (20) smoothing to maximize persistence and lower turnover cost
+    return DECAYLINEAR(raw_factor, 20)
```

