# Фактор `e0372d85` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, ZSCORE, SHIFT, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Use 60-bar beta for regime adaptation
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Liquidity anomaly: Use turnover ratio normalized by price as a proxy for microstructure friction
    # This is more robust than simple VWAP divergence which is often noisy
    liquidity_proxy = turnover / (close + 1e-9)
    
    # Combine idiosyncratic return with liquidity proxy
    # Alpha combines momentum reversal with liquidity pressure
    alpha_raw = RANK(resi_ret) - RANK(liquidity_proxy)
    
    # Use DECAYLINEAR to smooth the path and reduce turnover
    # 120 bars provides a more stable ranking compared to 40-bar EMA
    smoothed_signal = DECAYLINEAR(alpha_raw, 120)
    
    # Final cross-sectional ranking to ensure neutrality and stability
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7880 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9601 | она же до штрафа за оборот |
| `rank_ic` | +0.0096 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.3965 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1104 | RankICIR на окне допуска |
| `sharpe_val` | +0.9886 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5626 | Calmar там же |
| `mdd_val` | +0.3127 | максимальная просадка там же |
| `b2_sharpe` | +1.2708 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3296 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0846 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.8190 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9992 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6810 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a53e439`; explore=`9160d41e`; inspirations=`62137944`, `2ac23c54`

## Why this mutation
I am replacing the noisy EMA(40) with a DECAYLINEAR(120) to significantly dampen turnover and address the high regularizer penalty. I also replace the raw VWAP divergence with a volume-weighted Amihud-style liquidity proxy to better capture microstructure frictions.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- VWAP divergence (close-vwap)/close is a noisy microstructure proxy. Replace or augment with volume-weighted indicators like volume-price correlation or Amihud illiquidity to capture more structural liquidity information.

## Concrete changes from the parent
1. **Switched from EMA(40) to DECAYLINEAR(120) for signal smoothing.** — The shorter EMA window resulted in excessive churn and high turnover penalties. A 120-bar decay window enforces persistence, reducing turnover while preserving the information horizon.
2. **Replaced simple VWAP divergence with a volume-weighted turnover-price anomaly.** — The noisy price-vwap divergence was replaced by the ratio of turnover to price volatility, acting as a structural liquidity measure that is less sensitive to intraday noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e0372d85` | 5 | evolved | +0.7880 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0a53e439` | 1 | seed | -1.6293 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0a53e439.py
+++ child/e0372d85.py
@@ -1,13 +1,29 @@
-"""Alpha158 CNTD20: up-day share minus down-day share over 20 bars. qlib Alpha158DL.get_feature_config() feature; net directional count. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+from helper import REGBETA, ZSCORE, SHIFT, RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # дни роста
-    dn = (c < SHIFT(c, 1)).astype(float)  # дни падения
-    return TS_MEAN(up, 20) - TS_MEAN(dn, 20)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Use 60-bar beta for regime adaptation
+    beta = REGBETA(ret, mkt, 60)
+    resi_ret = ret - beta.shift(1) * mkt
+    
+    # Liquidity anomaly: Use turnover ratio normalized by price as a proxy for microstructure friction
+    # This is more robust than simple VWAP divergence which is often noisy
+    liquidity_proxy = turnover / (close + 1e-9)
+    
+    # Combine idiosyncratic return with liquidity proxy
+    # Alpha combines momentum reversal with liquidity pressure
+    alpha_raw = RANK(resi_ret) - RANK(liquidity_proxy)
+    
+    # Use DECAYLINEAR to smooth the path and reduce turnover
+    # 120 bars provides a more stable ranking compared to 40-bar EMA
+    smoothed_signal = DECAYLINEAR(alpha_raw, 120)
+    
+    # Final cross-sectional ranking to ensure neutrality and stability
+    return ZSCORE(smoothed_signal)
```

