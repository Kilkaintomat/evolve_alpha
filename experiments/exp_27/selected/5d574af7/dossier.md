# Фактор `5d574af7` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_143`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #143: Guotai-Junan Alpha191 factor. GTJA #143 is SELF-recursive (path-dependent); realised as the causal cumulative product of up-day returns. Data: c pc."""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(1)
    return (1 + ((c - pc) / pc).where(c > pc, 0.0)).cumprod()
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.0141 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.0054 | она же до штрафа за оборот |
| `rank_ic` | -0.0147 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.7265 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2087 | RankICIR на окне допуска |
| `sharpe_val` | +0.2206 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3682 | Calmar там же |
| `mdd_val` | +0.4612 | максимальная просадка там же |
| `b2_sharpe` | +0.5555 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1022 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0428 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3.4707 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a191_143`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

