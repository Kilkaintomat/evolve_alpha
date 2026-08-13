# Фактор `9dee32bf` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. VWAP Pressure: Close vs VWAP divergence (60-day EMA to lower turnover)
    # Divergence from daily VWAP often indicates temporary liquidity imbalances.
    vwap_divergence = EMA(close / vwap - 1, 60)

    # 2. Volume Intensity: Normalize volume by 60-day average
    # High volume confirms the pressure signal, increasing signal conviction.
    vol_norm = volume / EMA(volume, 60)

    # 3. Microstructure Range Adjustment: (High - Low) / Close
    # Normalizing by range volatility avoids over-leveraging high-beta junk stocks.
    range_vol = (high - low) / close
    vol_adj = EMA(range_vol, 60)

    # 4. Construct Composite Factor
    # Combine divergence and volume intensity, inverse-scaled by range volatility.
    # Using rank ensures cross-sectional stability and adherence to the neutral book requirement.
    combined_signal = (vwap_divergence * vol_norm) / (vol_adj + 1e-9)

    # Final ranking for beta-neutral projection
    return RANK(combined_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.4879 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.3011 | она же до штрафа за оборот |
| `rank_ic` | +0.0135 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9402 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1866 | RankICIR на окне допуска |
| `sharpe_val` | +0.4946 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6262 | Calmar там же |
| `mdd_val` | +0.3805 | максимальная просадка там же |
| `b2_sharpe` | +0.3149 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0458 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0621 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.7315 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9168 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`372753ca`; explore=`4a0a303e`; inspirations=`afa901a8`, `bf9070af`

## Why this mutation
The new mechanism replaces price-only momentum with a volume-weighted VWAP-close divergence and a range-based volatility component. This shift reduces style correlation by moving into microstructure-driven territory and addresses excessive turnover by using smoothed inputs rather than high-autocorrelation log-returns.

## Insights used
- strategy_mutation
- mechanism_diversity
- turnover_optimization

## Concrete changes from the parent
1. **Replaced pure price momentum with VWAP-close divergence weighted by normalized volume.** — VWAP-close divergence captures microstructure 'pressure' as prices revert to the volume-weighted average, providing a more robust signal than raw price trends while reducing correlation with canonical style anchors.
2. **Integrated range-based volatility (High/Low) to normalize signals and manage drawdown.** — Parkinson-like range volatility adjustments help stabilize the factor cross-sectionally, mitigating the deep drawdowns observed in price-only momentum strategies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9dee32bf` | 2 | evolved | -2.4879 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `372753ca` | 1 | seed | +0.4944 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/372753ca.py
+++ child/9dee32bf.py
@@ -1,12 +1,32 @@
-"""GTJA #152: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import RANK, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(TS_MEAN(SHIFT(SMA_CN(SHIFT(c / SHIFT(c, 9), 1), 9, 1), 1), 12) - TS_MEAN(SHIFT(SMA_CN(SHIFT(c / SHIFT(c, 9), 1), 9, 1), 1), 26), 9, 1)+    # Unstack data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+
+    # 1. VWAP Pressure: Close vs VWAP divergence (60-day EMA to lower turnover)
+    # Divergence from daily VWAP often indicates temporary liquidity imbalances.
+    vwap_divergence = EMA(close / vwap - 1, 60)
+
+    # 2. Volume Intensity: Normalize volume by 60-day average
+    # High volume confirms the pressure signal, increasing signal conviction.
+    vol_norm = volume / EMA(volume, 60)
+
+    # 3. Microstructure Range Adjustment: (High - Low) / Close
+    # Normalizing by range volatility avoids over-leveraging high-beta junk stocks.
+    range_vol = (high - low) / close
+    vol_adj = EMA(range_vol, 60)
+
+    # 4. Construct Composite Factor
+    # Combine divergence and volume intensity, inverse-scaled by range volatility.
+    # Using rank ensures cross-sectional stability and adherence to the neutral book requirement.
+    combined_signal = (vwap_divergence * vol_norm) / (vol_adj + 1e-9)
+
+    # Final ranking for beta-neutral projection
+    return RANK(combined_signal)
```

