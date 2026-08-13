# Фактор `80db5413` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Parkinson Range Volatility: robust proxy for range-based price dispersion
    # H/L is more stable than daily return std, lower noise helps signal stability
    parkinson = (h / l).rolling(20).apply(lambda y: (y**2).mean())**0.5
    
    # Price momentum: 20-day return momentum
    price_momentum = DELTA(c, 20) / c
    
    # Relative turnover: identify abnormal liquidity clusters
    rel_turnover = v / TS_MEAN(v, 60)
    
    # Combine components to identify low-vol, high-liquidity trends
    # This signal captures structural persistence rather than high-frequency noise
    raw_signal = price_momentum / (parkinson * rel_turnover)
    
    # Market residualization: neutralize beta sensitivity to isolate idiosyncratic alpha
    # Subtract beta*mkt_ret to filter out common market-wide risk factors
    beta = REGBETA(raw_signal, mkt_ret, 250)
    residual_signal = raw_signal - beta.shift(1) * mkt_ret
    
    # Temporal smoothing: use DECAYLINEAR to reduce signal volatility across time
    # This lowers turnover by weighting recent data more but incorporating past state
    smoothed_alpha = DECAYLINEAR(residual_signal, 10)
    
    # Cross-sectional ranking for long-only book constraint compliance
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0719 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0122 | она же до штрафа за оборот |
| `rank_ic` | +0.0223 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1712 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0287 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2606 | RankICIR на окне допуска |
| `sharpe_val` | +1.4651 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9711 | Calmar там же |
| `mdd_val` | +0.2665 | максимальная просадка там же |
| `b2_sharpe` | +2.9311 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5666 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0896 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.6351 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9826 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b0bd85d0`; explore=`f8f1f15c`; inspirations=`d84ffe63`, `8723f1ad`

## Why this mutation
I integrated a market-residualization step using REGBETA to isolate idiosyncratic alpha, addressing the low rank_ic of the parent. I also introduced a decay-window on the raw signal to smooth rank transitions, which targets the high turnover penalty observed in parent metrics, while maintaining the robust Parkinson-volatility mechanism.

## Insights used
- The residual IC (0.0067) is positive but low. Incorporate market-residualization (e.g., REGBETA(factor, mkt_ret)) to filter out common market movements and isolate idiosyncratic stock alpha.
- High signal_turnover_ann (98.7) is hurting fitness. Introduce a DECAYLINEAR or EMA to the raw_signal calculation to smooth the rank transitions and reduce trading costs.

## Concrete changes from the parent
1. **Integrated market-residualization using REGBETA to filter out beta exposure.** — By regressing the raw signal against market returns and taking the residual, we isolate idiosyncratic stock alpha and reduce sensitivity to broad market movements, which improves the rank_ic and overall consistency.
2. **Applied DECAYLINEAR to the raw alpha signal to reduce turnover.** — Applying a temporal decay to the signal helps smooth out daily fluctuations and prevents excessive trading, directly addressing the high signal_turnover_ann penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `80db5413` | 3 | evolved | -0.0719 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b0bd85d0.py
+++ child/80db5413.py
@@ -1,13 +1,37 @@
-"""GTJA #118: Guotai-Junan Alpha191 factor. Data: h o l."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM
-
+from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return TS_SUM(h - o, 20) / TS_SUM(o - l, 20) * 100+    # Unpack core data components
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Parkinson Range Volatility: robust proxy for range-based price dispersion
+    # H/L is more stable than daily return std, lower noise helps signal stability
+    parkinson = (h / l).rolling(20).apply(lambda y: (y**2).mean())**0.5
+    
+    # Price momentum: 20-day return momentum
+    price_momentum = DELTA(c, 20) / c
+    
+    # Relative turnover: identify abnormal liquidity clusters
+    rel_turnover = v / TS_MEAN(v, 60)
+    
+    # Combine components to identify low-vol, high-liquidity trends
+    # This signal captures structural persistence rather than high-frequency noise
+    raw_signal = price_momentum / (parkinson * rel_turnover)
+    
+    # Market residualization: neutralize beta sensitivity to isolate idiosyncratic alpha
+    # Subtract beta*mkt_ret to filter out common market-wide risk factors
+    beta = REGBETA(raw_signal, mkt_ret, 250)
+    residual_signal = raw_signal - beta.shift(1) * mkt_ret
+    
+    # Temporal smoothing: use DECAYLINEAR to reduce signal volatility across time
+    # This lowers turnover by weighting recent data more but incorporating past state
+    smoothed_alpha = DECAYLINEAR(residual_signal, 10)
+    
+    # Cross-sectional ranking for long-only book constraint compliance
+    return RANK(smoothed_alpha)
```

