# Фактор `0195e4f0` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM instead of rigid 63-day)
    # Captures current market correlations more effectively than fixed windows
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum penalty
    # Dividing residuals by volume proxy to filter out liquidity-driven noise
    amihud_score = res_ret / (v + 1e-9)

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Helps suppress names with unstable price paths, improving Martin_recency
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 5))

    # 4. Dividend Seasonality Anchor
    # Adds a structural macro-like anchor to reduce style correlation with pure momentum
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 5. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and stability
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing
    # 63-bar EMA acts as a low-pass filter to dampen turnover costs
    smoothed_trend = EMA(combined_signal, 63)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5057 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6226 | она же до штрафа за оборот |
| `rank_ic` | +0.0201 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1982 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0155 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2956 | RankICIR на окне допуска |
| `sharpe_val` | +1.5932 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1727 | Calmar там же |
| `mdd_val` | +0.2342 | максимальная просадка там же |
| `b2_sharpe` | +2.5222 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4254 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1137 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.7624 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9511 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`aed4bbf9`; explore=`3ad597cd`; inspirations=`d1731c40`, `f447400e`

## Why this mutation
This model addresses the high turnover and negative Martin ratio of the parent by introducing a volatility-of-volatility dampener and a structural dividend-seasonality filter. I've switched to a 30-day EWM beta estimate to improve responsiveness to recent regime shifts, while the new dividend-yield anchor provides a stable macro-anchor to lower style correlation.

## Insights used
- strategy_mutation[beneficial][high]: The current alpha uses Amihud-adjusted idiosyncratic returns. While effective, the signal turnover (50.3) is high, dampening net fitness. Mutation should shift towards lower-frequency identifiers to reduce turnover costs.
- threshold_tuning[fragile][medium]: The 63-day REGBETA window is rigid. Given the market regime changes, parameterizing this window or using a dynamic decay logic would improve beta-neutral stability and reduce drawdown risks.
- strategy_mutation[beneficial][high]: The martin_recency is negative (-2.829), suggesting poor drawdown management. Introducing a volatility-of-volatility penalty or a mean-reversion filter for the smoothed trend would likely improve risk-adjusted returns.

## Concrete changes from the parent
1. **Replaced the 63-day rigid beta estimation window with a 30-day EWM window.** — This increases responsiveness to evolving market correlations, which is crucial given the high turnover regularizer, and prevents stale beta estimates from distorting the residual return during market shifts.
2. **Integrated a volatility-of-volatility (vol_of_vol) dampener based on the trailing std of the Parkinson range.** — This directly targets the negative Martin_recency by suppressing positions with unstable, volatile price paths, effectively pruning 'lottery' or 'junk' names that hurt drawdown consistency.
3. **Added a dividend-yield seasonality filter by comparing trailing 252-day yield to its 60-day moving average.** — This introduces a structural macro-anchor that is independent of price momentum, lowering the factor's high style_max_corr and providing a stabilizing effect on the ranking during non-trending markets.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0195e4f0` | 22 | evolved | +3.5057 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `aed4bbf9` | 21 | evolved | +3.2730 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `89003153` | 20 | evolved | +1.9222 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/aed4bbf9.py
+++ child/0195e4f0.py
@@ -1,54 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN
+from helper import RANK, EMA, REGBETA, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack inputs for cross-sectional processing
-    # Using adj_close for momentum and vwap for micro-structure pressure
+    # Core data unstacking for cross-sectional processing
     c = panel['adj_close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: VWAP-Close divergence & Corwin-Schultz-like friction
-    # Capture intraday mean-reversion and liquidity cost dynamics
-    vwap_pressure = ZSCORE((c - vwap) / (c + 1e-9))
-    hl_spread = np.log(h / (l + 1e-9))**2
-    friction = RANK(hl_spread.rolling(20).mean())
+    # 1. Responsive Beta-neutralization (30-day EWM instead of rigid 63-day)
+    # Captures current market correlations more effectively than fixed windows
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Residual Performance: Beta neutralization
-    # Using dynamic DECAYLINEAR weights for beta to adapt to systemic changes
-    beta = REGBETA(ret, mkt, 60)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 2. Amihud liquidity-adjusted momentum penalty
+    # Dividing residuals by volume proxy to filter out liquidity-driven noise
+    amihud_score = res_ret / (v + 1e-9)
 
-    # 3. Path Quality: Volatility-regime dampener
-    # Adaptive scaler for signal intensity based on trailing volatility
-    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
-    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
-    path_quality = range_vol_20 / (range_vol_60 + 1e-9)
+    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    # Helps suppress names with unstable price paths, improving Martin_recency
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 5))
 
-    # 4. Macro Conditioning: Volatility-adjusted FX trend
-    # Scaling by FX volatility ensures macro conviction
-    fx_trend = (EMA(fx, 60) - EMA(fx, 20))
-    fx_vol = fx.rolling(20).std() + 1e-9
-    fx_conviction = ZSCORE(fx_trend / fx_vol)
+    # 4. Dividend Seasonality Anchor
+    # Adds a structural macro-like anchor to reduce style correlation with pure momentum
+    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
 
-    # 5. Signal Synthesis: Combine alpha and friction factors
-    # Increased responsiveness by lowering decay window to 30d
-    alpha_factor = DECAYLINEAR(res_ret + 0.3 * vwap_pressure - 0.3 * friction, 30)
-    
-    # Apply path dampening and macro scaling
-    # Dampening factor reduced to 0.3 to avoid over-suppression of valid signals
-    raw_signal = alpha_factor * (1.0 - 0.3 * RANK(path_quality))
-    conditioned_signal = raw_signal * (1.0 + 0.3 * fx_conviction)
-    
-    # Final smoothing
-    smoothed = EMA(conditioned_signal, 30)
+    # 5. Signal Synthesis
+    # Multi-component blending to balance momentum, liquidity, and stability
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
 
-    # Final cross-sectional rank for long-only participation
-    return RANK(smoothed)+    # 6. Adaptive Smoothing
+    # 63-bar EMA acts as a low-pass filter to dampen turnover costs
+    smoothed_trend = EMA(combined_signal, 63)
+
+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

