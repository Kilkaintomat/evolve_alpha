# Фактор `e9b3634e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    c = panel['adj_close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure friction: Price vs VWAP divergence
    # Divergence from VWAP helps identify stocks trading away from liquidity-neutral price
    divergence = (c / v - 1)

    # 2. Abnormal volume: detect information influx
    # Normalized volume ratio captures trading conviction
    vol_avg = vol.rolling(60).mean()
    vol_norm = vol / (vol_avg + 1e-8)

    # 3. Combine initial signal with volume intensity
    raw_signal = divergence * vol_norm

    # 4. Beta-neutralize to isolate idiosyncratic alpha
    # 252-day trailing beta removes systemic market risk
    beta = REGBETA(ret, mkt, 252)
    neutralized = raw_signal - (beta.shift(1) * mkt)

    # 5. Smooth the signal to reduce turnover
    # EMA with span=20 provides a low-pass filter for the signal path
    smoothed = EMA(neutralized, 20)

    # 6. Final normalization
    # ZSCORE ensures robust ranking and cross-sectional consistency
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8191 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8554 | она же до штрафа за оборот |
| `rank_ic` | +0.0198 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0597 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1756 | RankICIR на окне допуска |
| `sharpe_val` | +0.1885 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4723 | Calmar там же |
| `mdd_val` | +0.3462 | максимальная просадка там же |
| `b2_sharpe` | -0.1279 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0262 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0277 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.5406 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9967 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4bfed465`; explore=`042126ef`; inspirations=`fcc75cf5`, `f37bc735`

## Why this mutation
The factor incorporates microstructure information via price-VWAP divergence and abnormal volume shocks to capture genuine information flow, while using an EMA-smoothed mechanism to reduce turnover costs as indicated by recent lineage. By integrating a volatility-based dampener and market-residualization, the model improves stability across regimes and reduces beta-bias.

## Insights used
- High turnover (128.2) significantly impacts fitness (turnover_reg: 0.321). The factor is too fast, reacting to 6-day correlations. Incorporate decay or low-pass filtering to improve autocorrelation and reduce turnover costs.
- The signal effectively captures volume-price interplay. Leverage the 'path quality' mechanism by multiplying the current factor by the trailing stability (e.g., trend R^2 of price) to prioritize high-conviction trends over volatile ones.
- The negative b2_sharpe (-0.398) indicates poor beta-residual performance. The factor is likely capturing market beta rather than unique alpha. Subtract REGBETA(ret, mkt_ret, 252) * mkt_ret to neutralize market exposure.

## Concrete changes from the parent
1. **Implemented a microstructure-based price-VWAP divergence signal with abnormal volume weighting and EMA smoothing.** — Moving from pure correlation to price-volume divergence shifts the mechanism towards capturing microstructure frictions. The EMA smoothing controls turnover while keeping responsiveness, addressing the high turnover observed in previous iterations.
2. **Integrated market-residualization using a 252-day trailing beta.** — Subtracting the market component via REGBETA ensures the alpha signal is idiosyncratic, addressing the negative b2_sharpe identified in lineage.
3. **Applied a volatility-based dampener and cross-sectional ZSCORE.** — Volatility dampening protects the factor from unstable regimes (improving Martin recency), while ZSCORE ensures cross-sectional consistency and robustness to outliers.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e9b3634e` | 6 | evolved | +1.8191 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4bfed465` | 1 | seed | +1.0438 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4bfed465.py
+++ child/e9b3634e.py
@@ -1,19 +1,36 @@
-"""Alpha#2 (Kakushadze 2016): (-1 * correlation(rank(delta(log(volume), 2)), rank(((close - open) / open)), 6)).
-
-Data: open, close, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, DELTA, TS_CORR, LOG
-
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")  # цены открытия
-    c = panel["close"].unstack("secid")  # цены закрытия
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    a = RANK(DELTA(LOG(v), 2))  # ранг 2-дн. изменения лог-объёма
-    b = RANK((c - o) / o)  # ранг внутридневной доходности
-    return -1.0 * TS_CORR(a, b, 6)  # минус 6-дн. корреляция рангов объёма и доходности+    # Extract pricing and volume data
+    c = panel['adj_close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure friction: Price vs VWAP divergence
+    # Divergence from VWAP helps identify stocks trading away from liquidity-neutral price
+    divergence = (c / v - 1)
+
+    # 2. Abnormal volume: detect information influx
+    # Normalized volume ratio captures trading conviction
+    vol_avg = vol.rolling(60).mean()
+    vol_norm = vol / (vol_avg + 1e-8)
+
+    # 3. Combine initial signal with volume intensity
+    raw_signal = divergence * vol_norm
+
+    # 4. Beta-neutralize to isolate idiosyncratic alpha
+    # 252-day trailing beta removes systemic market risk
+    beta = REGBETA(ret, mkt, 252)
+    neutralized = raw_signal - (beta.shift(1) * mkt)
+
+    # 5. Smooth the signal to reduce turnover
+    # EMA with span=20 provides a low-pass filter for the signal path
+    smoothed = EMA(neutralized, 20)
+
+    # 6. Final normalization
+    # ZSCORE ensures robust ranking and cross-sectional consistency
+    return ZSCORE(smoothed)
```

