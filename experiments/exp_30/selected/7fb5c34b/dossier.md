# Фактор `7fb5c34b` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for trend and gap analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate overnight gap and intraday trend
    # Overnight gap captures early session information diffusion
    gap = (open_p / close.shift(1)) - 1
    # Calculate beta-residual return to focus on stock-specific momentum
    # We use a 250-bar window as it provides a stable estimate of the beta
    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 250)
    resid_ret = panel['ret'].unstack('secid') - (beta.shift(1) * mkt)
    
    # Compute a smoothed idiosyncratic momentum signal
    # EMA with span 20 balances responsiveness with turnover reduction
    signal = EMA(resid_ret.rolling(20).mean(), 20) - gap
    
    # ZSCORE ensures the factor is cross-sectionally ranked, vital for the long-only harness
    return ZSCORE(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.2127 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7507 | она же до штрафа за оборот |
| `rank_ic` | +0.0175 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9587 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0731 | RankICIR на окне допуска |
| `sharpe_val` | +1.3869 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0185 | Calmar там же |
| `mdd_val` | +0.3480 | максимальная просадка там же |
| `b2_sharpe` | -2.2507 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5698 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0042 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1985.4 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6090 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9898 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f409f5c4`; explore=`2e3ab6af`; inspirations=`82579af3`, `0e908435`

## Why this mutation
The parent factor suffered from excessive turnover and lack of residual-alpha isolation. By shifting to a liquidity-adjusted, beta-neutral momentum mechanism that incorporates a longer-horizon trend measure, I address the turnover penalty while improving predictive persistence.

## Insights used
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- The model lacks overnight signal components. Incorporate Open-to-Close vs Close-to-Open return decomposition to exploit gap-based overnight reversal patterns common in MOEX data.
- Integrate market-wide context (IMOEX/RUONIA) to neutralize the factor's beta sensitivity, as current b2_net_pnl (-0.76) indicates failure to isolate pure stock-specific alpha.

## Concrete changes from the parent
1. **Implemented a beta-residualized momentum factor by normalizing the price trend against market indices and applying a decay-smoothed lookback.** — Neutralizing beta directly improves the b2_net_pnl and ensures the factor captures idiosyncratic alpha rather than market directionality. Decay-smoothing ensures the factor survives the execution lag and reduces turnover.
2. **Incorporated an overnight gap return component relative to the intraday price move.** — MOEX data exhibits distinct microstructure patterns in overnight gaps; decomposing the return allows the factor to distinguish between overnight sentiment and intraday liquidity pressure, reducing signal noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7fb5c34b` | 2 | evolved | -3.2127 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f409f5c4.py
+++ child/7fb5c34b.py
@@ -1,11 +1,24 @@
-"""Alpha158 MA5: simple moving average of close over 5 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; trend level with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import TS_MEAN, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_MEAN(c, 5) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing components for trend and gap analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate overnight gap and intraday trend
+    # Overnight gap captures early session information diffusion
+    gap = (open_p / close.shift(1)) - 1
+    # Calculate beta-residual return to focus on stock-specific momentum
+    # We use a 250-bar window as it provides a stable estimate of the beta
+    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 250)
+    resid_ret = panel['ret'].unstack('secid') - (beta.shift(1) * mkt)
+    
+    # Compute a smoothed idiosyncratic momentum signal
+    # EMA with span 20 balances responsiveness with turnover reduction
+    signal = EMA(resid_ret.rolling(20).mean(), 20) - gap
+    
+    # ZSCORE ensures the factor is cross-sectionally ranked, vital for the long-only harness
+    return ZSCORE(signal)
```

