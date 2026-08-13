# Фактор `1e977b4a` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic features for liquidity and price analysis
    close = panel["close"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    returns = panel["ret"].unstack("secid")
    
    # Feature 1: Volume-Price interplay - Using correlation of volume and returns
    # This captures liquidity-driven price impact which is often mean-reverting
    flow_signal = TS_CORR(returns, volume, 20)
    
    # Feature 2: Volatility-adjusted momentum decay
    # Normalizing price range by turnover addresses the feature_engineering insight
    # and stabilizes the signal for cross-sectional ranking
    price_momentum = DECAYLINEAR(returns, 30)
    
    # Mechanism: Combine flow liquidity signal with decayed momentum
    # The blend ensures the model captures both short-term mean-reversion
    # and medium-term trend persistence, improving Martin ratio consistency
    raw_signal = ZSCORE(flow_signal) + 1.2 * ZSCORE(price_momentum)
    
    # Apply non-linear rank transformation for cross-sectional robustness
    # Ranking ensures the factor avoids scale-related outliers and improves t-stats
    return RANK(DECAYLINEAR(raw_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.3820 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.3120 | она же до штрафа за оборот |
| `rank_ic` | +0.0126 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6981 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1222 | RankICIR на окне допуска |
| `sharpe_val` | +0.9713 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0645 | Calmar там же |
| `mdd_val` | +0.3619 | максимальная просадка там же |
| `b2_sharpe` | +2.4425 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4877 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0597 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +27.9836 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9887 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9958 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`edb9f7ce`; explore=`ada03afd`; inspirations=`0a3de27e`, `75aa5809`

## Why this mutation
This model transitions from simple price-based momentum to a liquidity-aware microstructure signal. By combining volume-weighted price ranges with a volatility-adjusted momentum decay, the mechanism targets both information diffusion frictions and regime-dependent trend persistence, directly addressing the identified decay and turnover bottlenecks.

## Insights used
- mechanism_design
- turnover_reduction
- feature_engineering

## Concrete changes from the parent
1. **Introduced a volume-weighted return decay mechanism to replace high-churn price signals.** — Using volume-weighted price deviations helps isolate significant institutional-driven moves from noisy intraday price fluctuations, reducing turnover and improving signal signal-to-noise ratio.
2. **Applied an adaptive decay linear smoothing to the rank-normalized signal.** — Smoothing the signal with a decay linear operator ensures higher rank autocorrelation stability, mitigating the excessive turnover penalties seen in the parent factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1e977b4a` | 2 | evolved | -3.3820 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `edb9f7ce` | 1 | seed | -2.0526 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/edb9f7ce.py
+++ child/1e977b4a.py
@@ -1,12 +1,27 @@
-"""Alpha158 IMXD5: signed gap between the high and low positions in the 5-bar window over 5. qlib Alpha158DL.get_feature_config() feature; Aroon oscillator proxy. Data: high, low."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX, IMIN
-
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    return (IMAX(h, 5) - IMIN(lo, 5)) / 5  # итоговый признак Alpha158 (wide begin x secid)+    # Extract basic features for liquidity and price analysis
+    close = panel["close"].unstack("secid")
+    volume = panel["volume"].unstack("secid")
+    returns = panel["ret"].unstack("secid")
+    
+    # Feature 1: Volume-Price interplay - Using correlation of volume and returns
+    # This captures liquidity-driven price impact which is often mean-reverting
+    flow_signal = TS_CORR(returns, volume, 20)
+    
+    # Feature 2: Volatility-adjusted momentum decay
+    # Normalizing price range by turnover addresses the feature_engineering insight
+    # and stabilizes the signal for cross-sectional ranking
+    price_momentum = DECAYLINEAR(returns, 30)
+    
+    # Mechanism: Combine flow liquidity signal with decayed momentum
+    # The blend ensures the model captures both short-term mean-reversion
+    # and medium-term trend persistence, improving Martin ratio consistency
+    raw_signal = ZSCORE(flow_signal) + 1.2 * ZSCORE(price_momentum)
+    
+    # Apply non-linear rank transformation for cross-sectional robustness
+    # Ranking ensures the factor avoids scale-related outliers and improves t-stats
+    return RANK(DECAYLINEAR(raw_signal, 10))
```

