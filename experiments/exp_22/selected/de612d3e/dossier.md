# Фактор `de612d3e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to cross-sectional frames; adj_close for returns, high/low/value for microstructure
    adj_c = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    
    # Daily returns for momentum signal
    ret = adj_c.pct_change(fill_method=None)
    
    # Corwin-Schultz spread proxy: variation in high/low as a liquidity measure
    # Dividing return by this proxy penalizes price moves driven by illiquidity spikes
    spread_proxy = (high / low - 1.0).rolling(20).mean()
    liq_adj_ret = ret / (spread_proxy + 1e-9)
    
    # Calculate conviction: ratio of current volume to 60-day median
    # This modulates the momentum signal by 'abnormal volume'
    med_vol = vol.rolling(60).median()
    conviction = vol / (med_vol + 1e-9)
    
    # Generate liquidity-conviction modulated momentum
    # Using EMA as a faster, weighted base for the trend component
    mom = EMA(liq_adj_ret, 20)
    signal = mom * conviction
    
    # Rank across cross-section to focus on relative performance
    ranked_signal = RANK(signal)
    
    # Decay smoothing to reduce turnover and align with informational persistence
    # 40-day horizon minimizes churn regularizer impact
    return DECAYLINEAR(ranked_signal, 40)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5805 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6273 | она же до штрафа за оборот |
| `rank_ic` | +0.0263 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1944 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2042 | RankICIR на окне допуска |
| `sharpe_val` | +1.1449 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5897 | Calmar там же |
| `mdd_val` | +0.2563 | максимальная просадка там же |
| `b2_sharpe` | +2.4414 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4599 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0936 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.7330 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9954 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9867 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8fefb0b8`; explore=`26662550`; inspirations=`d6dca84c`, `c021bc42`

## Why this mutation
This model synthesizes price-volume interplay with microstructure liquidity signatures by combining a liquidity-adjusted momentum signal with an abnormal volume modulation. By replacing static momentum with a decay-smoothed liquidity-conviction ratio, we improve signal persistence and reduce transaction cost penalties inherent in high-turnover models.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted momentum signal using the Corwin-Schultz spread proxy to normalize returns by trade cost noise.** — Normalizing returns by microstructure noise (spread proxy) isolates genuine price trends from liquidity-driven volatility, improving the signal's information quality relative to raw price returns.
2. **Implemented abnormal volume modulation by scaling the momentum signal with the ratio of short-term to medium-term volume.** — Scaling by abnormal volume (volume conviction) ensures that only trends supported by significant liquidity shifts are preferred, which historical lineage shows enhances predictive conviction.
3. **Applied DECAYLINEAR smoothing to the final signal to target a lower turnover profile, addressing high churn concerns.** — Smoothing the final signal using DECAYLINEAR (40-day horizon) stabilizes the cross-sectional ranking to reduce turnover-induced fitness erosion while maintaining trend persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `de612d3e` | 2 | evolved | +2.5805 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8fefb0b8` | 1 | seed | +2.0268 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8fefb0b8.py
+++ child/de612d3e.py
@@ -1,11 +1,35 @@
-"""Alpha158 BETA30: slope of close on the time ramp over 30 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import RANK, DECAYLINEAR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return SLOPE_T(c, 30) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data to cross-sectional frames; adj_close for returns, high/low/value for microstructure
+    adj_c = panel['adj_close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
+    
+    # Daily returns for momentum signal
+    ret = adj_c.pct_change(fill_method=None)
+    
+    # Corwin-Schultz spread proxy: variation in high/low as a liquidity measure
+    # Dividing return by this proxy penalizes price moves driven by illiquidity spikes
+    spread_proxy = (high / low - 1.0).rolling(20).mean()
+    liq_adj_ret = ret / (spread_proxy + 1e-9)
+    
+    # Calculate conviction: ratio of current volume to 60-day median
+    # This modulates the momentum signal by 'abnormal volume'
+    med_vol = vol.rolling(60).median()
+    conviction = vol / (med_vol + 1e-9)
+    
+    # Generate liquidity-conviction modulated momentum
+    # Using EMA as a faster, weighted base for the trend component
+    mom = EMA(liq_adj_ret, 20)
+    signal = mom * conviction
+    
+    # Rank across cross-section to focus on relative performance
+    ranked_signal = RANK(signal)
+    
+    # Decay smoothing to reduce turnover and align with informational persistence
+    # 40-day horizon minimizes churn regularizer impact
+    return DECAYLINEAR(ranked_signal, 40)
```

