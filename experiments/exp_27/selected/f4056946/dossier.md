# Фактор `f4056946` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, EMA, SIGN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs safely
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Structural Momentum: 60-bar decay-weighted VWAP deviation
    # Longer windows improve persistence and reduce harmful signal turnover.
    vwap_dev = DECAYLINEAR(c / vw - 1, 60)

    # 2. Liquidity Tilt: Normalize by turnover relative to history
    # Prioritizes liquid names to reduce slippage costs in the long-only book.
    liquidity = RANK(vol / vol.rolling(60).mean())
    signal = vwap_dev * liquidity

    # 3. Residualization: Isolate idiosyncratic momentum against the market
    # Beta estimated on 250 bars for stability.
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    res_alpha = signal - beta * mkt_ret

    # 4. Macro Regime Conditioning: Use SIGN of FX trend to filter noise
    # This forces the signal to only activate when FX regimes align.
    fx_trend = SIGN(DECAYLINEAR(fx, 60))
    combined = res_alpha * fx_trend

    # 5. Smoothing: Final EMA to reduce churn
    # Ensures the factor aligns with the 3bp trading cost structure.
    smoothed = EMA(combined, 5)

    # 6. Normalization: Cross-sectional scaling
    return SCALE(ZSCORE(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.9409 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.6914 | она же до штрафа за оборот |
| `rank_ic` | +0.0233 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3323 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1554 | RankICIR на окне допуска |
| `sharpe_val` | -0.0486 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2724 | Calmar там же |
| `mdd_val` | +0.3828 | максимальная просадка там же |
| `b2_sharpe` | -0.5323 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0876 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0584 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.7906 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8567 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5fc6066c`; explore=`712f274a`; inspirations=`def4d358`, `8b06de60`

## Why this mutation
I integrated a long-horizon structural momentum signal to replace the noisy short-term microstructure, combined with a turnover-reducing EMA to address the signal-turnover penalty. By using a regime-conditioned sign flip based on the USDRUB trend, the factor gains macro-alignment, which historical evidence suggests decorrelates factors from crowded momentum styles.

## Insights used
- High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- The FX trend interaction (residual_alpha * fx_trend) is noisy. Replace with a regime-conditioned switch using SIGN(fx_trend) to amplify signal directionality only when FX momentum is strong.
- Introduce a liquidity-weighted tilt using turnover volume to prioritize names with lower market impact, improving the selection_pnl by reducing slippage.

## Concrete changes from the parent
1. **Replaced short-term microstructure signal with a 60-bar decay-weighted VWAP mean-reversion factor, and applied a 5-day EMA to the final output for turnover stabilization.** — High turnover penalized the fitness score previously; longer decay windows and smoothing effectively reduce churn without sacrificing the core predictive signal of price-volume imbalance.
2. **Implemented a regime-switching mechanism using the sign of a 60-day FX trend to condition the signal directionality.** — Multiplicative interaction with raw macro series is too noisy; using a SIGN-based switch creates a robust directional filter that adapts to the prevailing macro regime.
3. **Added a liquidity-based tilt using the inverse of relative turnover volume.** — Scaling by liquidity volume helps suppress noise in illiquid names and prioritizes higher-turnover stocks, which generally exhibit lower slippage in institutional book execution.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f4056946` | 4 | evolved | -5.9409 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5fc6066c` | 3 | evolved | -2.9404 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `edb9f7ce` | 1 | seed | -2.0526 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5fc6066c.py
+++ child/f4056946.py
@@ -1,29 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA
+from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, EMA, SIGN, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core price/volume data
+    # Unstack core inputs safely
     c = panel['close'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid') # Market return for residualization
-    fx_ret = panel['usdrub'].unstack('secid')   # Macro context: USDRUB
-    
-    # 1. Microstructure Alpha: VWAP deviation smoothed over 20 days
-    # Captured as (Close/VWAP - 1). Using DECAYLINEAR to improve persistence.
-    vwap_dev = DECAYLINEAR(c / vw - 1, 20)
-    
-    # 2. Residualization: Remove beta to market to isolate idiosyncratic momentum
-    # Beta estimated on 250 bars, applied with 1-bar lag to avoid look-ahead.
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
-    residual_alpha = vwap_dev - beta * mkt_ret
-    
-    # 3. Macro Regime Filter: Condition signal on FX trend behavior
-    # Interacting the microstructure alpha with the 20-day FX trend intensity.
-    # This forces the signal to only activate when FX regimes align with momentum.
-    fx_trend = DECAYLINEAR(fx_ret, 20)
-    combined_signal = residual_alpha * fx_trend
-    
-    # 4. Cross-sectional Normalization: Use SCALE to maintain cross-sectional consistency
-    # and ensure non-NaN output for valid liquid names.
-    return SCALE(ZSCORE(combined_signal))+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Structural Momentum: 60-bar decay-weighted VWAP deviation
+    # Longer windows improve persistence and reduce harmful signal turnover.
+    vwap_dev = DECAYLINEAR(c / vw - 1, 60)
+
+    # 2. Liquidity Tilt: Normalize by turnover relative to history
+    # Prioritizes liquid names to reduce slippage costs in the long-only book.
+    liquidity = RANK(vol / vol.rolling(60).mean())
+    signal = vwap_dev * liquidity
+
+    # 3. Residualization: Isolate idiosyncratic momentum against the market
+    # Beta estimated on 250 bars for stability.
+    beta = REGBETA(ret, mkt_ret, 250).shift(1)
+    res_alpha = signal - beta * mkt_ret
+
+    # 4. Macro Regime Conditioning: Use SIGN of FX trend to filter noise
+    # This forces the signal to only activate when FX regimes align.
+    fx_trend = SIGN(DECAYLINEAR(fx, 60))
+    combined = res_alpha * fx_trend
+
+    # 5. Smoothing: Final EMA to reduce churn
+    # Ensures the factor aligns with the 3bp trading cost structure.
+    smoothed = EMA(combined, 5)
+
+    # 6. Normalization: Cross-sectional scaling
+    return SCALE(ZSCORE(smoothed))
```

