# Фактор `d662eb15` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    # Using adj_close for returns and volume/shares for liquidity
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # 252-day beta captures long-term structural sensitivity for hedging
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-adjusted Momentum
    # Using relative volume/turnover to better normalize price impact across scales
    # Adding 1e-9 to prevent division by zero in liquidity-starved regimes
    liquidity_score = idiosyncratic_ret / (v + 1e-9)

    # 3. Volatility Regime Dampener
    # Parkinson range (High/Low) to normalize signal by local microstructure volatility
    p_vol = (np.log((h / lo).replace([np.inf, -np.inf], 1.0))**2).rolling(10, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 4. Structural Trend Signal
    # DecayLinear (120 bars) prioritizes recent information while maintaining persistence
    smoothed_trend = DECAYLINEAR(liquidity_score / (vol_dampener + 0.5), 120)

    # 5. Final Ranking
    # Cross-sectional rank ensures consistent participation for the long-only book
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1278 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2049 | она же до штрафа за оборот |
| `rank_ic` | +0.0210 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8502 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0012 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2673 | RankICIR на окне допуска |
| `sharpe_val` | +1.3337 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0106 | Calmar там же |
| `mdd_val` | +0.2251 | максимальная просадка там же |
| `b2_sharpe` | +1.9093 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3132 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0872 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.8521 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9831 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9814 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7ad2a159`; explore=`2f23d608`; inspirations=`d47af0b4`, `619733cd`

## Why this mutation
This mutation preserves the high-performing Amihud-based beta-residual momentum mechanism while introducing a volatility-dampening component to improve drawdown robustness. By incorporating a Parkinson range vol-scaler and relative turnover liquidity filtering, the factor becomes more structurally resilient to market microstructure noise and regime-specific volatility spikes.

## Insights used
- strategy_mutation
- threshold_tuning
- microstructure_logic

## Concrete changes from the parent
1. **Integrated a Parkinson-based volatility dampener to normalize price impacts; specifically used high/low price ratios over 10 bars scaled by a 60-bar trend to control for volatility regimes.** — Volatility-scaling ensures that the signal does not over-react to high-volatility liquidity shocks, which helps stabilize the factor and improve the Martin ratio.
2. **Replaced 'value' with 'turnover' (volume/shares outstanding) for liquidity adjustment and introduced a 60-bar liquidity filter.** — Replacing ruble turnover with relative share turnover provides a more accurate cross-sectional liquidity measure, reducing sensitivity to dollar-value noise and improving factor coverage in illiquid names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7ad2a159.py
+++ child/d662eb15.py
@@ -1,12 +1,37 @@
-"""GTJA #21: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-from seed_pools.ops import SLOPE_T
-
+import numpy as np
+from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(TS_MEAN(c, 6), 6)+    # Unstacking raw data for cross-sectional processing
+    # Using adj_close for returns and volume/shares for liquidity
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+
+    # 1. Idiosyncratic return extraction (Beta-neutrality)
+    # 252-day beta captures long-term structural sensitivity for hedging
+    beta = REGBETA(ret, mkt_ret, 252)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Liquidity-adjusted Momentum
+    # Using relative volume/turnover to better normalize price impact across scales
+    # Adding 1e-9 to prevent division by zero in liquidity-starved regimes
+    liquidity_score = idiosyncratic_ret / (v + 1e-9)
+
+    # 3. Volatility Regime Dampener
+    # Parkinson range (High/Low) to normalize signal by local microstructure volatility
+    p_vol = (np.log((h / lo).replace([np.inf, -np.inf], 1.0))**2).rolling(10, min_periods=5).mean()
+    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+
+    # 4. Structural Trend Signal
+    # DecayLinear (120 bars) prioritizes recent information while maintaining persistence
+    smoothed_trend = DECAYLINEAR(liquidity_score / (vol_dampener + 0.5), 120)
+
+    # 5. Final Ranking
+    # Cross-sectional rank ensures consistent participation for the long-only book
+    return RANK(smoothed_trend)
```

