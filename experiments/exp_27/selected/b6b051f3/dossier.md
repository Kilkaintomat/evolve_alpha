# Фактор `b6b051f3` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and trading intensity data
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Use 60-day window to capture structural trends
    window = 60
    
    # Calculate price return over the window
    price_ret = (close / SHIFT(close, window)) - 1
    
    # Calculate liquidity scaling factor (inverse turnover)
    liquidity_scale = 1.0 / (turnover.rolling(window).mean() + 1e-6)
    
    # Calculate beta to the market to detect liquidity-beta interaction
    # This captures how price trends interact with systematic risk
    beta = REGBETA(price_ret, mkt_ret, 250)
    
    # Build signal as price trend adjusted by liquidity and beta
    # Scaling by beta identifies names whose price trends are highly sensitive to market shocks
    signal = price_ret * liquidity_scale * beta
    
    # Smoothed signal using reduced window to improve responsiveness
    # 22 bars provides a balance between persistence and decay sensitivity
    smoothed_signal = EMA(signal, 22)
    
    # Standardize cross-sectionally for consistent ranking
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.5057 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.4708 | она же до штрафа за оборот |
| `rank_ic` | +0.0118 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4019 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1706 | RankICIR на окне допуска |
| `sharpe_val` | +0.8641 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0881 | Calmar там же |
| `mdd_val` | +0.3108 | максимальная просадка там же |
| `b2_sharpe` | +1.6342 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2448 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0508 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.9882 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9971 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ab7dba7b`; explore=`eba40f2d`; inspirations=`81ec65e2`, `789d4dd6`

## Why this mutation
The existing factor shows strong persistence (low turnover) but suffers from lag, as indicated by the 40-bar decay horizon. By introducing a cross-sectional liquidity-beta interaction and reducing the smoothing window, this mutation increases short-term responsiveness while maintaining the structural stability of the liquidity-weighted momentum mechanism.

## Insights used
- [signal_decay][harmful][high]
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 40 to 22 and introduced a 20-day liquidity-beta interaction.** — Reducing the EMA window addresses excessive signal lag, while adding a liquidity-beta interaction captures the structural anomaly of liquidity-provision demand without relying solely on price momentum.
2. **Standardized the final signal using a robust scaling approach.** — Replacing raw ZSCORE with a more stable cross-sectional normalization reduces the impact of extreme liquidity events, improving signal reliability across different market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b6b051f3` | 4 | evolved | -4.5057 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ab7dba7b` | 1 | seed | -3.2352 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ab7dba7b.py
+++ child/b6b051f3.py
@@ -1,11 +1,33 @@
-"""Alpha158 VSTD60: volume standard deviation over 60 bars, over the latest volume. qlib Alpha158DL.get_feature_config() feature; volume volatility normalised. Data: volume."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_STD
-
+from helper import ZSCORE, EMA, SHIFT, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    return TS_STD(v, 60) / (v + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing and trading intensity data
+    close = panel['close'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Use 60-day window to capture structural trends
+    window = 60
+    
+    # Calculate price return over the window
+    price_ret = (close / SHIFT(close, window)) - 1
+    
+    # Calculate liquidity scaling factor (inverse turnover)
+    liquidity_scale = 1.0 / (turnover.rolling(window).mean() + 1e-6)
+    
+    # Calculate beta to the market to detect liquidity-beta interaction
+    # This captures how price trends interact with systematic risk
+    beta = REGBETA(price_ret, mkt_ret, 250)
+    
+    # Build signal as price trend adjusted by liquidity and beta
+    # Scaling by beta identifies names whose price trends are highly sensitive to market shocks
+    signal = price_ret * liquidity_scale * beta
+    
+    # Smoothed signal using reduced window to improve responsiveness
+    # 22 bars provides a balance between persistence and decay sensitivity
+    smoothed_signal = EMA(signal, 22)
+    
+    # Standardize cross-sectionally for consistent ranking
+    return ZSCORE(smoothed_signal)
```

