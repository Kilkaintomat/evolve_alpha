# Фактор `9b5cb58a` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and VWAP for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-VWAP deviation captures institutional order flow pressure
    # Deviation from vwap is a classic micro-anomaly; normalize by price
    # Use a 60-bar EMA to drastically reduce signal noise/churn as per insight
    pressure = EMA((close - vwap) / close, 60)

    # 2. Add a trend component to improve decay horizon and signal persistence
    # 20-day return captures the momentum style edge
    trend = (close / SHIFT(close, 20)) - 1.0

    # 3. Liquidity conditioning with stable volume metric
    # Use 20-bar EMA of turnover as a conviction weight
    liq_conviction = EMA(turnover, 20)

    # 4. Integrate signals: Combine pressure and trend, weighted by liquidity
    # This hybrid approach balances fast micro-anomalies with longer-term trends
    combined_signal = (pressure + 0.5 * trend) * liq_conviction

    # 5. Cross-sectional normalization using RANK for improved stability
    # RANK prevents outliers from dominating the long-only book formation
    factor = RANK(combined_signal)

    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9854 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.8248 | она же до штрафа за оборот |
| `rank_ic` | +0.0132 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6760 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1736 | RankICIR на окне допуска |
| `sharpe_val` | +1.1038 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3753 | Calmar там же |
| `mdd_val` | +0.3066 | максимальная просадка там же |
| `b2_sharpe` | +2.8455 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6277 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0903 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +64.2341 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9223 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`268c61e7`; explore=`174630f9`; inspirations=`011484b2`, `1d57894b`

## Why this mutation
I am addressing the harmful signal turnover and rigidity observed in the parent by introducing a 60-bar EMA to smooth the microstructure signal and by incorporating a multi-day trend component to enhance the decay horizon. These changes preserve the established liquidity-based mechanism while robustifying it against high-frequency noise and improving alignment with the model's desired persistence characteristics.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_refinement][rigid][high]
- [statistical_robustness][fragile][medium]

## Concrete changes from the parent
1. **Increased signal smoothing and introduced a multi-day trend component; specifically switched from 10-bar to 60-bar EMA for the microstructure signal and added a 20-day return momentum term.** — Increasing the EMA window directly addresses the excessive turnover penalty, while the addition of a trend component mitigates the decay horizon issues associated with pure microstructure noise, helping the signal persist over the T+1 execution lag.
2. **Replaced ZSCORE with RANK for cross-sectional normalization.** — RANK is more robust to outlier values in liquidity and price metrics, which improves the stability of the long-only book ranking and reduces the impact of extreme cross-sectional noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9b5cb58a` | 3 | evolved | -1.9854 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `268c61e7` | 2 | evolved | -1.9983 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8723f1ad` | 1 | seed | -1.1849 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/268c61e7.py
+++ child/9b5cb58a.py
@@ -1,30 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, TS_MEAN
+from helper import ZSCORE, EMA, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and liquidity metrics for illiquidity measure
-    # Using turnover (volume/shares) and absolute returns as standard inputs
+    # Extract pricing, liquidity, and VWAP for microstructure analysis
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
-    
-    # Amihud illiquidity: absolute return / ruble turnover
-    # This captures the price impact per unit of liquidity, a structural friction measure
-    # Median liquidity over 30 days provides stable regime estimation
-    iliq = TS_MEAN(abs(ret) / (val + 1e-9), 30)
-    
-    # Macro-conditioning: scale illiquidity by the 30-day FX trend
-    # High illiquidity in a weakening FX context (rising USDRUB) often signals risk aversion
-    fx_trend = fx / TS_MEAN(fx, 30)
-    
-    # Calculate raw signal: combine illiquidity with macro-sensitivity
-    # Use ZSCORE to keep the signal continuous and rank-invariant
-    raw_signal = ZSCORE(iliq * fx_trend)
-    
-    # Apply EMA smoothing to reduce daily noise and portfolio turnover
-    # 20-bar window acts as a low-pass filter to improve signal persistence
-    smoothed = EMA(raw_signal, 20)
-    
-    # Return ZSCORE to ensure a robust cross-sectional ordering
-    return ZSCORE(smoothed)+
+    # 1. Price-VWAP deviation captures institutional order flow pressure
+    # Deviation from vwap is a classic micro-anomaly; normalize by price
+    # Use a 60-bar EMA to drastically reduce signal noise/churn as per insight
+    pressure = EMA((close - vwap) / close, 60)
+
+    # 2. Add a trend component to improve decay horizon and signal persistence
+    # 20-day return captures the momentum style edge
+    trend = (close / SHIFT(close, 20)) - 1.0
+
+    # 3. Liquidity conditioning with stable volume metric
+    # Use 20-bar EMA of turnover as a conviction weight
+    liq_conviction = EMA(turnover, 20)
+
+    # 4. Integrate signals: Combine pressure and trend, weighted by liquidity
+    # This hybrid approach balances fast micro-anomalies with longer-term trends
+    combined_signal = (pressure + 0.5 * trend) * liq_conviction
+
+    # 5. Cross-sectional normalization using RANK for improved stability
+    # RANK prevents outliers from dominating the long-only book formation
+    factor = RANK(combined_signal)
+
+    return factor
```

