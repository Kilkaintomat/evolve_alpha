# Фактор `c633c803` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and turnover for liquidity-momentum interaction
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate daily returns
    ret = adj_c.pct_change(fill_method=None)
    
    # Calculate Amihud-style liquidity proxy: daily absolute return per ruble turnover
    amihud = ret.abs() / (val + 1e-6)
    
    # Calculate volatility scaling using 20-day trailing standard deviation
    # Dampens influence of high-volatility regimes
    vol_scale = TS_STD(ret, 20)
    
    # Create a 20-day momentum signal adjusted by liquidity and volatility
    # momentum / (liquidity * volatility) focuses on quality of returns
    mom = EMA(ret, 20)
    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9) / (vol_scale + 1e-9)
    
    # Add a macro-conditioned tilt using USDRUB returns to capture regime-specific alpha
    # This helps reduce style correlation by interacting with external macro drivers
    macro_tilt = usdrub.pct_change(fill_method=None).rolling(20).mean()
    factor_with_macro = liq_adj_mom + (liq_adj_mom * macro_tilt)
    
    # Apply DECAYLINEAR to smooth the factor with a 20-day horizon
    # 20-day window balances responsiveness and turnover reduction
    return DECAYLINEAR(factor_with_macro, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5429 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6011 | она же до штрафа за оборот |
| `rank_ic` | +0.0260 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7800 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2497 | RankICIR на окне допуска |
| `sharpe_val` | +1.7876 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3324 | Calmar там же |
| `mdd_val` | +0.2967 | максимальная просадка там же |
| `b2_sharpe` | +2.3216 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3993 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0830 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.2792 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9922 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9069 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`c021bc42`; inspirations=`8fefb0b8`, `9f790892`

## Why this mutation
I am combining the strong Amihud liquidity-adjustment mechanism from the high-fitness parent with a new volatility-normalized momentum signal to address poor tail-risk management (martin_recency) and high turnover. By incorporating a volatility-based suppression mechanism and tuning the decay window, I expect to stabilize the factor and reduce the turnover-regularizer impact while improving rank-based predictability.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt.
- [strategy_mutation][fragile][high]: The negative martin_recency (-2.257) suggests poor tail-risk management. Incorporate a volatility-scaling mechanism.
- [threshold_tuning][rigid][medium]: The factor is too stable (autocorr 0.994), leading to lower RankICIR (0.110). Reduce the DECAYLINEAR smoothing window to 20.

## Concrete changes from the parent
1. **Introduced volatility scaling by dividing momentum signals by the trailing 20-day standard deviation of returns.** — This dampens signal intensity during high-volatility regimes, directly addressing the negative Martin ratio by reducing exposure to volatile, low-quality moves.
2. **Reduced the DECAYLINEAR horizon from 40 to 20 days and introduced a USDRUB-based macro tilt.** — Shorter decay allows for faster adaptation to regime shifts, while the USDRUB interaction breaks style correlation with pure momentum, diversifying the alpha source.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c633c803` | 3 | evolved | +2.5429 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

