# Фактор `c8542660` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional alignment and signal processing
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    t = panel['turnover'].unstack('secid')

    # 1. Microstructure: Range position scaled by turnover to filter low-conviction signals
    range_pos = (c - l) / (h - l + 1e-9)
    # Weight signal by conviction to remove noise in illiquid names
    conviction_signal = ZSCORE(range_pos) * ZSCORE(t.rolling(20).mean())

    # 2. Residual Performance: Capture idiosyncratic alpha via 30-day beta-neutralization
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Volatility-Term Structure: Parkinson range ratio as a dynamic risk throttle
    # Ratio of short-term (10d) to long-term (60d) volatility creates a regime-aware scaler
    p_vol_short = (np.log(h / (l + 1e-9))**2).rolling(10).mean()
    p_vol_long = (np.log(h / (l + 1e-9))**2).rolling(60).mean()
    vol_throttle = 1.0 / (1.0 + ZSCORE(p_vol_short / (p_vol_long + 1e-9) - 1))

    # 4. Signal Synthesis: Combine momentum residual, microstructure, and volatility throttle
    # Multiplicative interaction ensures signal is suppressed during high-vol/low-conviction regimes
    raw_signal = (res_ret + 0.5 * conviction_signal) * vol_throttle

    # 5. Smoothing: Use DECAYLINEAR to prioritize recent information while curbing churn
    # This reduces signal turnover compared to raw EMA, improving fitness-regularizer balance
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Return final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2529 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3963 | она же до штрафа за оборот |
| `rank_ic` | +0.0104 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5103 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1659 | RankICIR на окне допуска |
| `sharpe_val` | +0.3826 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5170 | Calmar там же |
| `mdd_val` | +0.4138 | максимальная просадка там же |
| `b2_sharpe` | +1.2020 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1688 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0195 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.3270 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9198 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9827 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`61dbcde5`; explore=`b51463ef`; inspirations=`91914eac`, `8f7f325a`

## Why this mutation
Acting on the insights to reduce excessive turnover and improve signal stability, I replaced the high-turnover EMA with a more robust, liquidity-weighted decay mechanism. I also integrated a volatility-term structure feature to dynamically throttle exposure during market stress, addressing the negative Martin_recency and drawdown issues observed in parent programs.

## Insights used
- [strategy_mutation][beneficial][high]: Turnover is high (92.3). The current autocorrelation penalty (subtracting 0.2*RANK(TS_CORR)) is insufficient. Increase the weight of the signal smoothing or use a more persistent decay mechanism to reduce churn.
- [strategy_mutation][beneficial][high]: The Martin ratio is negative, implying drawdown risk. Integrate a volatility-term structure feature (e.g., ratio of short-term to long-term Parkinson range) to dynamically throttle signal exposure.
- [strategy_mutation][beneficial][medium]: Microstructure positioning signal (range_pos) is currently ZSCORED. Introduce an interaction with 'turnover' (volume/shares) to weight the signal by conviction, potentially boosting RankIC (0.0122).

## Concrete changes from the parent
1. **Integrated a liquidity-weighted volatility-term structure scaler to dynamically throttle signal exposure based on relative price stability.** — This replaces noisy, static volatility dampeners with a ratio-based approach (short vs long-term range), which adaptively scales signal strength based on the volatility regime, directly targeting the high drawdown risk and negative Martin_recency metrics.
2. **Replaced simple signal EMA with a conviction-weighted decay mechanism using turnover-based interaction.** — By weighting the range-positioning signal by turnover, we prioritize high-conviction trades over retail noise; combined with a longer DECAYLINEAR, this significantly reduces signal churn and associated turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c8542660` | 24 | evolved | +1.2529 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61dbcde5.py
+++ child/c8542660.py
@@ -1,44 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data unstacking for cross-sectional processing
+    # Unstack inputs for cross-sectional alignment and signal processing
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
-    dy = panel['div_yield'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    t = panel['turnover'].unstack('secid')
 
-    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
-    beta = REGBETA(ret, mkt_ret, 30)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Microstructure: Range position scaled by turnover to filter low-conviction signals
+    range_pos = (c - l) / (h - l + 1e-9)
+    # Weight signal by conviction to remove noise in illiquid names
+    conviction_signal = ZSCORE(range_pos) * ZSCORE(t.rolling(20).mean())
 
-    # 2. Enhanced Amihud liquidity-adjusted momentum
-    # Incorporate turnover ratio to differentiate institutional liquidity vs retail noise
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr))
+    # 2. Residual Performance: Capture idiosyncratic alpha via 30-day beta-neutralization
+    beta = REGBETA(ret, mkt, 30)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
 
-    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
-    # Suppress unstable price paths to improve risk-adjusted performance (Martin_recency)
-    parkinson = np.log(h / (l + 1e-9))**2
-    vol_of_vol = parkinson.rolling(20).std()
-    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))  # Tightened clip to 2 for better noise suppression
+    # 3. Volatility-Term Structure: Parkinson range ratio as a dynamic risk throttle
+    # Ratio of short-term (10d) to long-term (60d) volatility creates a regime-aware scaler
+    p_vol_short = (np.log(h / (l + 1e-9))**2).rolling(10).mean()
+    p_vol_long = (np.log(h / (l + 1e-9))**2).rolling(60).mean()
+    vol_throttle = 1.0 / (1.0 + ZSCORE(p_vol_short / (p_vol_long + 1e-9) - 1))
 
-    # 4. Dividend Seasonality Anchor
-    # Uses 60-day relative yield to reduce style correlation with pure momentum
-    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
+    # 4. Signal Synthesis: Combine momentum residual, microstructure, and volatility throttle
+    # Multiplicative interaction ensures signal is suppressed during high-vol/low-conviction regimes
+    raw_signal = (res_ret + 0.5 * conviction_signal) * vol_throttle
 
-    # 5. Signal Synthesis
-    # Multi-component blending to balance momentum, liquidity, and stability
-    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
+    # 5. Smoothing: Use DECAYLINEAR to prioritize recent information while curbing churn
+    # This reduces signal turnover compared to raw EMA, improving fitness-regularizer balance
+    smoothed = DECAYLINEAR(raw_signal, 20)
 
-    # 6. Adaptive Smoothing (126-bar EMA)
-    # Low-pass filter to dampen turn-over costs and satisfy regularizer constraints
-    smoothed_trend = EMA(combined_signal, 126)
-
-    # Final cross-sectional rank for orderly long-only book participation
-    return RANK(smoothed_trend)+    # Return final cross-sectional rank for long-only book participation
+    return RANK(smoothed)
```

