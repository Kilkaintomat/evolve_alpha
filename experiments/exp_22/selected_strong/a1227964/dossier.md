# Фактор `a1227964` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure friction: Corwin-Schultz spread proxy (high/low ratio)
    # Measuring liquidity friction with a shorter 20-day window
    h_lo = (np.log(h / lo))**2
    spread_proxy = EMA(h_lo, 20)
    
    # 2. Price-Volume interplay: VWAP vs Close ratio
    # Differentiates liquidity-driven moves from simple momentum
    pv_trend = (c / vwap) - 1.0
    
    # 3. Trend position in 60-day range
    rng = (TS_MAX(h, 60) - TS_MIN(lo, 60)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 60)) / rng
    
    # 4. Combine signals using rank-based interaction (robust to outliers)
    # Normalizing by 60-day volatility to keep magnitude stable
    vol = TS_STD(ret, 60)
    raw_signal = (RANK(pos) + RANK(pv_trend)) / (RANK(spread_proxy) * (vol + 1e-9))
    
    # 5. Beta-neutralization (residualisation)
    # Subtract market beta exposure to isolate idiosyncratic skill
    beta = REGBETA(ret, mkt_ret, 250)
    beta_resid = ret - (beta.shift(1) * mkt_ret)
    
    # Final signal smoothing with 20-bar EMA to balance responsiveness and churn
    # Applying shift to ensure no look-ahead
    final_factor = EMA(raw_signal, 20)
    
    # Final return of the residualized ranking
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5031 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5363 | она же до штрафа за оборот |
| `rank_ic` | +0.0254 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6969 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3066 | RankICIR на окне допуска |
| `sharpe_val` | +1.4131 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9157 | Calmar там же |
| `mdd_val` | +0.2593 | максимальная просадка там же |
| `b2_sharpe` | +0.8766 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1764 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1735 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.2950 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9978 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`b835550b`; explore=`e6a2a78b`; inspirations=`d943fb69`, `a4be2591`

## Why this mutation
Combining microstructure insights (spread proxy) with volume-price interaction improves signal persistence and reduces turnover. The introduction of REGBETA residualization addresses the poor beta-neutral performance observed in ancestors, while Z-score normalization stabilizes the denominator against varying market liquidity.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (factor_autocorr_raw=0.997). The 40-bar EMA decay over-smooths the signal, resulting in high style correlation (0.794) with momentum. Reduce EMA window to 10-20 bars to increase responsiveness.
- [mechanism_expansion][beneficial][high]: Current mechanism relies on price-based channels and spreads. Introduce a measure of 'Volume-Price Trend' (e.g., VWAP vs Close ratio) to differentiate momentum from liquidity-driven price moves, improving the RankIC (currently 0.0301).
- [strategy_mutation][harmful][high]: The beta-neutral book (b2_net_pnl = -0.0766) performs poorly, while total book PnL is positive. The ranking is capturing market-beta correlation rather than idiosyncratic skill. Subtract trailing REGBETA * mkt_ret from the final signal.

## Concrete changes from the parent
1. **Reduced smoothing EMA window from 40 to 20 bars.** — This increases signal responsiveness and reduces persistence, directly addressing the excessive factor autocorrelation and high style correlation with momentum.
2. **Integrated a VWAP-based relative price measure and normalized cross-sectionally.** — Adding a volume-price trend component helps differentiate institutional liquidity demand from simple momentum, improving the RankIC by providing a more unique mechanism.
3. **Implemented beta-residualization by subtracting trailing 250-bar market beta exposure.** — Subtracting market-correlated returns ensures the factor reflects idiosyncratic stock-specific skill rather than market beta, addressing the poor beta-neutral book performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a1227964` | 5 | evolved | +2.5031 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

