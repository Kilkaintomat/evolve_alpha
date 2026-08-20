# Фактор `66d4b414` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure signal: normalized price-VWAP divergence captures liquidity-driven pressure
    # Using ZSCORE ensures the signal is stable cross-sectionally before aggregation
    pressure = (c - vwap) / (c + 1e-9)
    raw_micro = ZSCORE(pressure)

    # 2. Market-neutralization: filter out systemic beta exposure from the momentum component
    # REGBETA allows us to capture the idiosyncratic return residue relative to IMOEX
    idiosyncratic_ret = RET_RESIDUAL = ret - REGBETA(ret, mkt_ret, 250) * mkt_ret.shift(1)
    
    # 3. Combine signals: synthesize microstructure pressure with residualized return momentum
    # The interaction between short-term mean reversion (inverse pressure) and medium-term trend (residualized return) 
    # provides a balanced alpha signal
    combined_alpha = -raw_micro + ZSCORE(idiosyncratic_ret.rolling(20).mean())

    # 4. Decay: apply linear decay to smooth signal transitions and reduce signal turnover 
    # This addresses the issue of high execution costs identified in the lineage
    smoothed_alpha = DECAYLINEAR(combined_alpha, 20)

    # 5. Final ranking for cross-sectional consistency
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0497 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9623 | она же до штрафа за оборот |
| `rank_ic` | +0.0240 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7479 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1297 | RankICIR на окне допуска |
| `sharpe_val` | +0.8842 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1712 | Calmar там же |
| `mdd_val` | +0.3160 | максимальная просадка там же |
| `b2_sharpe` | +2.0838 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4044 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0655 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.9792 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9853 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9925 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`b0bd85d0`; explore=`f8f1f15c`; inspirations=`d84ffe63`, `96cf0863`

## Why this mutation
I integrated a liquidity-aware microstructure signal (VWAP divergence) with a market-residualized momentum component to move away from pure price momentum. By introducing decay and normalizing inputs via ZSCORE, I addressed high turnover and sensitivity to outliers while isolating idiosyncratic alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][harmful][medium]
- [mechanism_diversification][fragile][high]
- [signal_refinement][beneficial][medium]

## Concrete changes from the parent
1. **Integrated market-residualization using REGBETA.** — Residualizing the price signal against the market index filters out beta-driven noise, allowing the alpha factor to focus on idiosyncratic stock-specific performance, which improves the rank ICIR.
2. **Added DECAYLINEAR to smooth the raw signal and reduce turnover.** — High signal turnover was identified as a drag on fitness. Smoothing the signal with a 20-bar decay window stabilizes the cross-sectional ranking and significantly lowers execution costs.
3. **Replaced raw ratios with ZSCORE-normalized price-VWAP pressure.** — Outliers in price-ratio calculations often explode; ZSCORE scaling ensures a consistent distributional shape, making the factor more robust and less sensitive to transient price spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `66d4b414` | 3 | evolved | -3.0497 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b0bd85d0.py
+++ child/66d4b414.py
@@ -1,13 +1,31 @@
-"""GTJA #118: Guotai-Junan Alpha191 factor. Data: h o l."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM
-
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return TS_SUM(h - o, 20) / TS_SUM(o - l, 20) * 100+    # Unpack core data components
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure signal: normalized price-VWAP divergence captures liquidity-driven pressure
+    # Using ZSCORE ensures the signal is stable cross-sectionally before aggregation
+    pressure = (c - vwap) / (c + 1e-9)
+    raw_micro = ZSCORE(pressure)
+
+    # 2. Market-neutralization: filter out systemic beta exposure from the momentum component
+    # REGBETA allows us to capture the idiosyncratic return residue relative to IMOEX
+    idiosyncratic_ret = RET_RESIDUAL = ret - REGBETA(ret, mkt_ret, 250) * mkt_ret.shift(1)
+    
+    # 3. Combine signals: synthesize microstructure pressure with residualized return momentum
+    # The interaction between short-term mean reversion (inverse pressure) and medium-term trend (residualized return) 
+    # provides a balanced alpha signal
+    combined_alpha = -raw_micro + ZSCORE(idiosyncratic_ret.rolling(20).mean())
+
+    # 4. Decay: apply linear decay to smooth signal transitions and reduce signal turnover 
+    # This addresses the issue of high execution costs identified in the lineage
+    smoothed_alpha = DECAYLINEAR(combined_alpha, 20)
+
+    # 5. Final ranking for cross-sectional consistency
+    return RANK(smoothed_alpha)
```

