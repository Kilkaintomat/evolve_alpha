# Фактор `910a7371` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure and liquidity analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson range volatility: captures intraday microstructure spread
    # This replaces momentum with a measure of liquidity-driven volatility friction
    range_vol = (high - low) / (close + 1e-9)
    
    # Isolate idiosyncratic liquidity-beta using a 60-bar rolling residualization
    # This removes market influence, focusing on stock-specific alpha
    beta_vol = REGBETA(range_vol, mkt_ret, 60)
    resid_vol = range_vol - beta_vol.shift(1) * mkt_ret

    # Interact the residual liquidity risk with raw turnover conviction
    # Liquid stocks with high residual range-spreads are targeted for mean-reversion
    raw_signal = resid_vol * RANK(turnover)

    # Apply DECAYLINEAR to smooth the signal and optimize turnover against costs
    # A 30-bar window balances signal responsiveness with the 10x turnover goal
    smoothed_signal = DECAYLINEAR(raw_signal, 30)

    # Rank and ZSCORE for cross-sectional alignment in the long-only book
    # This maintains a rank-invariant signal distribution
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.7781 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.7350 | она же до штрафа за оборот |
| `rank_ic` | -0.0105 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.0216 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2102 | RankICIR на окне допуска |
| `sharpe_val` | -0.1277 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1108 | Calmar там же |
| `mdd_val` | +0.5254 | максимальная просадка там же |
| `b2_sharpe` | -0.4665 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0913 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1370 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.2345 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9955 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9941 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`539448df`; explore=`e66a910d`; inspirations=`d2521ab1`, `7a2e97e7`

## Why this mutation
I replaced the momentum-based alpha with a microstructure-based liquidity-beta interaction to escape saturation and address high correlation with style anchors. By introducing intraday range-based volatility, the model now targets idiosyncratic liquidity shocks rather than trend persistence, directly addressing the style_max_corr issue.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [turnover_tuning][fragile][medium]

## Concrete changes from the parent
1. **Replaced momentum-based alpha with a microstructure liquidity-beta interaction using Parkinson range volatility.** — The original model was a momentum-volume clone. Using (high-low)/close range as a volatility-adjustment mechanism captures regime-dependent spread friction, creating an idiosyncratic signal that is not correlated with traditional trend factors.
2. **Implemented residuals against market returns to isolate idiosyncratic liquidity alpha.** — Residualizing the microstructure pressure against market returns ensures the signal reflects fundamental stock-specific liquidity dynamics rather than beta-driven market noise, improving RankIC stability.
3. **Adjusted signal smoothing to balance information decay and execution costs.** — Reducing the decay horizon while maintaining a rank-based smoothing structure lowers the turnover regularizer penalty, specifically targeting the high turnover observed in the parent's autocorrelation diagnostics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `910a7371` | 5 | evolved | -0.7781 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `539448df` | 4 | evolved | +0.8291 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e44ff79b` | 3 | evolved | -1.2639 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `13fd886f` | 1 | seed | +0.3317 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/539448df.py
+++ child/910a7371.py
@@ -1,36 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+from helper import RANK, DECAYLINEAR, ZSCORE, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract unstacked data for cross-sectional calculation
+    # Extract pricing components for microstructure and liquidity analysis
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
 
-    # Microstructure pressure: divergence from vwap
-    pressure = (close / vwap) - 1.0
+    # Parkinson range volatility: captures intraday microstructure spread
+    # This replaces momentum with a measure of liquidity-driven volatility friction
+    range_vol = (high - low) / (close + 1e-9)
     
-    # Residualize pressure to neutralize market beta influence
-    # Using a 250-bar lookback for robust beta estimation
-    beta_pressure = REGBETA(pressure, mkt_ret, 250)
-    resid_pressure = pressure - beta_pressure.shift(1) * mkt_ret
+    # Isolate idiosyncratic liquidity-beta using a 60-bar rolling residualization
+    # This removes market influence, focusing on stock-specific alpha
+    beta_vol = REGBETA(range_vol, mkt_ret, 60)
+    resid_vol = range_vol - beta_vol.shift(1) * mkt_ret
 
-    # Liquidity proxy: normalized turnover to measure shock interest
-    # ZSCORE ensures comparability across the cross-section
-    avg_turnover = turnover.rolling(60).mean()
-    liquidity = ZSCORE(turnover / (avg_turnover + 1e-9))
+    # Interact the residual liquidity risk with raw turnover conviction
+    # Liquid stocks with high residual range-spreads are targeted for mean-reversion
+    raw_signal = resid_vol * RANK(turnover)
 
-    # Interact residual pressure with liquidity to capture idiosyncratic exhausted momentum
-    # This interaction targets the microstructure anomaly while avoiding pure momentum correlation
-    raw_signal = resid_pressure * liquidity
+    # Apply DECAYLINEAR to smooth the signal and optimize turnover against costs
+    # A 30-bar window balances signal responsiveness with the 10x turnover goal
+    smoothed_signal = DECAYLINEAR(raw_signal, 30)
 
-    # Smooth with an extended decay window to prioritize persistent signals
-    # Window of 65 bars reduces turnover to meet the maintenance target (~10x)
-    smoothed_signal = DECAYLINEAR(raw_signal, 65)
-
-    # Rank final smoothed signal for long-only book construction
-    # This approach maintains coverage while providing a robust ranking
-    return RANK(smoothed_signal)+    # Rank and ZSCORE for cross-sectional alignment in the long-only book
+    # This maintains a rank-invariant signal distribution
+    return RANK(ZSCORE(smoothed_signal))
```

