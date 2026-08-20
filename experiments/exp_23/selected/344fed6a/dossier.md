# Фактор `344fed6a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Gap Alpha: Volume-weighted to isolate high-conviction overnight news
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    vol_norm = val / val.rolling(20).mean()
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))

    # 2. Residual Momentum: Idiosyncratic skill extraction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Macro-conditioning: Using 60-day trend to capture structural FX regimes
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    momentum = momentum * (1.0 + 0.5 * RANK(usd_trend))

    # 4. Volatility-of-Volatility: Risk premium adjustment
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_of_vol = TS_STD(parkinson, 20)

    # 5. Amihud Liquidity Gate with relaxed sigmoid sensitivity (5.0) to improve coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 6. Combined signal with dynamic weighting
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)

    # 7. Regime adjustment using turnover and volatility proxy to dampen during stress
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))

    # 8. Final EMA smoothing (12-day window) to balance responsiveness vs turnover
    return RANK(EMA(raw_signal * regime_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5554 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6845 | она же до штрафа за оборот |
| `rank_ic` | +0.0418 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8255 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0019 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3101 | RankICIR на окне допуска |
| `sharpe_val` | +1.4066 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9134 | Calmar там же |
| `mdd_val` | +0.2396 | максимальная просадка там же |
| `b2_sharpe` | +1.6902 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3040 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1253 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.6309 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9674 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`ba275127`; explore=`8c148e5c`; inspirations=`e33e220b`, `2ae9d9e2`

## Why this mutation
I introduced a dual-layer regime modulation using a longer 60-day USDRUB trend window to improve macro stability and incorporated an intrinsic volume-weighted gap measure to reduce signal noise. By adjusting the Amihud liquidity gate sensitivity, I stabilized universe coverage during high-volatility regimes, addressing the fragile performance of previous thresholding.

## Insights used
- [parameter_tuning][beneficial][medium]
- [mechanism_design][fragile][medium]
- [liquidity_gate][rigid][medium]

## Concrete changes from the parent
1. **Extended the macro-regime conditioning window and refined the liquidity-gate sigmoid sensitivity.** — Increasing the USDRUB trend window to 60 days provides a more robust indicator of sustained FX regimes, while reducing the sigmoid sensitivity in the Amihud gate to 5.0 prevents excessive signal suppression during high-liquidity regimes.
2. **Replaced the additive gap_alpha component with a volume-weighted cross-sectional ranking.** — Scaling by volume-relative turnover identifies 'high-conviction' gaps driven by informed participants, reducing noise from shallow overnight gaps and improving the consistency of the reversal mechanism.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `344fed6a` | 39 | evolved | +3.5554 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ba275127` | 37 | evolved | +3.4696 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1701fb9a` | 36 | evolved | +3.3712 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ba275127.py
+++ child/344fed6a.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,38 +12,39 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Gap Alpha: Normalized to prevent outlier dominance
+    # 1. Improved Gap Alpha: Volume-weighted to isolate high-conviction overnight news
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    vol_norm = val / val.rolling(20).mean()
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))
 
-    # 2. Intraday Momentum Exhaustion: Range ratio (High-Low / Open-Close)
-    # Captures intraday exhaustion signals complementing the gap decomposition
-    range_ratio = ZSCORE((high - low) / (np.abs(close - open_p) + 1e-9))
-
-    # 3. Microstructure friction: Corwin-Schultz spread proxy
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-
-    # 4. Residual Momentum
+    # 2. Residual Momentum: Idiosyncratic skill extraction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 5. Amihud Liquidity Gate with EMA smoothing to reduce noise
+    # 3. Macro-conditioning: Using 60-day trend to capture structural FX regimes
+    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
+    momentum = momentum * (1.0 + 0.5 * RANK(usd_trend))
+
+    # 4. Volatility-of-Volatility: Risk premium adjustment
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    vol_of_vol = TS_STD(parkinson, 20)
+
+    # 5. Amihud Liquidity Gate with relaxed sigmoid sensitivity (5.0) to improve coverage
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined Signal with volatility-weighted integration
-    # Using range_ratio to modulate the momentum sensitivity
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.1 * range_ratio
+    # 6. Combined signal with dynamic weighting
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)
 
-    # 7. Regime adjustment using Parkinson volatility
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    # 7. Regime adjustment using turnover and volatility proxy to dampen during stress
+    vol_proxy = DECAYLINEAR(parkinson**2, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))
 
-    # 8. Final smoothing: Window 8 strikes a balance between stability and responsiveness
-    return RANK(EMA(raw_signal * regime_gate, 8))+    # 8. Final EMA smoothing (12-day window) to balance responsiveness vs turnover
+    return RANK(EMA(raw_signal * regime_gate, 12))
```

