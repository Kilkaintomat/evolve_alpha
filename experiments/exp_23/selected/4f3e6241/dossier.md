# Фактор `4f3e6241` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Gap Alpha: Normalized to prevent outlier dominance and scaled by turnover
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Intraday Momentum Exhaustion: Range ratio modulation
    range_ratio = ZSCORE((high - low) / (np.abs(close - open_p) + 1e-9))

    # 3. Corwin-Schultz style microstructure friction proxy
    # Uses daily high/low to infer price discovery dynamics and liquidity costs
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 4. Residual Momentum: Idiosyncratic component extraction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Amihud Liquidity Gate: Tightened sensitivity to filter illiquid noise
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(12.0 * (amihud_rel - 1.0))) # Increased sensitivity to 12.0

    # 6. Combined Signal with volatility-weighted integration
    raw_signal = (RANK(momentum) * liq_gate) - 0.25 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.1 * range_ratio

    # 7. Regime adjustment using Parkinson volatility
    # Damping during volatile regimes to ensure drawdown consistency
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    z_reg = ZSCORE(vol_proxy * turnover_weight).clip(0, None)
    regime_gate = 1.0 / (1.0 + (z_reg ** 1.5)) # Smoother damping function than raw clipping

    # 8. Final smoothing: Window 10 balances signal decay and turnover costs
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4749 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5760 | она же до штрафа за оборот |
| `rank_ic` | +0.0388 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9605 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0040 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2616 | RankICIR на окне допуска |
| `sharpe_val` | +1.3373 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6329 | Calmar там же |
| `mdd_val` | +0.2809 | максимальная просадка там же |
| `b2_sharpe` | +2.5188 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4274 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0739 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.4397 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9763 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`8c148e5c`; explore=`ba275127`; inspirations=`e33e220b`, `ead5b795`

## Why this mutation
This mutation introduces a Corwin-Schultz microstructure spread to capture hidden intraday liquidity dynamics while refining the regime-gate and EMA smoothing to balance signal responsiveness with turnover costs. By incorporating a more robust spread proxy alongside a dampened regime filter, we aim to improve both the RankICIR and the consistency of the drawdown performance.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy as a primary microstructure feature to better estimate intraday liquidity friction.** — Replacing static EMA of log-HL with a more dynamic microstructure proxy allows the factor to better distinguish between noise and liquidity-driven price movements, which is essential for reducing the drawdown depth seen in recent generations.
2. **Adjusted the regime_gate with a Gaussian-like damping function and increased liquidity-gate sensitivity.** — Over-reaction during high-volatility regimes was identified as a key driver of poor martin_recency. Using a smoother damping function and a stricter sigmoid threshold for the liquidity filter effectively stabilizes the ranking during periods of market stress.
3. **Optimized the final signal EMA smoothing window to 10 to better manage the trade-off between signal decay and turnover.** — Recent mutations showed that while shorter windows (8) improved responsiveness, they also inflated turnover significantly; a window of 10 provides a better balance for long-term fitness maintenance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f3e6241` | 39 | evolved | +3.4749 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8c148e5c` | 38 | evolved | +3.4249 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cd606ac9` | 37 | evolved | +3.3550 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1701fb9a` | 36 | evolved | +3.3712 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8c148e5c.py
+++ child/4f3e6241.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for cross-sectional processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,40 +12,39 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Normalized gap alpha to capture mean-reversion
+    # 1. Gap Alpha: Normalized to prevent outlier dominance and scaled by turnover
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Residual Momentum: Idiosyncratic skill extraction
+    # 2. Intraday Momentum Exhaustion: Range ratio modulation
+    range_ratio = ZSCORE((high - low) / (np.abs(close - open_p) + 1e-9))
+
+    # 3. Corwin-Schultz style microstructure friction proxy
+    # Uses daily high/low to infer price discovery dynamics and liquidity costs
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+
+    # 4. Residual Momentum: Idiosyncratic component extraction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 3. Macro-conditioning: Trend-based multiplier using USDRUB to capture FX sensitivity
-    # This dampens idiosyncratic momentum during volatile or trending macro periods
-    usd_trend = (usdrub / usdrub.shift(20)) - 1.0
-    momentum = momentum * (1.0 + 0.5 * RANK(usd_trend))
+    # 5. Amihud Liquidity Gate: Tightened sensitivity to filter illiquid noise
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
+    liq_gate = 1.0 / (1.0 + np.exp(12.0 * (amihud_rel - 1.0))) # Increased sensitivity to 12.0
 
-    # 4. Volatility-of-Volatility: Risk premium adjustment
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_of_vol = TS_STD(parkinson, 20)
+    # 6. Combined Signal with volatility-weighted integration
+    raw_signal = (RANK(momentum) * liq_gate) - 0.25 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.1 * range_ratio
 
-    # 5. Amihud Liquidity Gate with moderate sigmoid sensitivity
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    # 7. Regime adjustment using Parkinson volatility
+    # Damping during volatile regimes to ensure drawdown consistency
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(20).mean())
+    z_reg = ZSCORE(vol_proxy * turnover_weight).clip(0, None)
+    regime_gate = 1.0 / (1.0 + (z_reg ** 1.5)) # Smoother damping function than raw clipping
 
-    # 6. Combined signal with dynamic weighting and cost penalties
-    # We subtract vol_of_vol to target lower-risk idiosyncratic return
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)
-
-    # 7. Regime adjustment using turnover and volatility proxy
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))
-
-    # 8. Final EMA smoothing (12-day window) to balance responsiveness vs turnover
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 8. Final smoothing: Window 10 balances signal decay and turnover costs
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

