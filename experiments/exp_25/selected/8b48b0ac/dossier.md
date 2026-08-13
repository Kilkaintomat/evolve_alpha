# Фактор `8b48b0ac` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_042`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#42 (Kakushadze 2016): (rank((vwap - close)) / rank((vwap + close))).

Data: close, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    return RANK(vw - c) / RANK(vw + c)  # контрарианская позиция vwap-close, взвешенная уровнем цены
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -6.3796 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.9919 | она же до штрафа за оборот |
| `rank_ic` | -0.0076 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.8813 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1413 | RankICIR на окне допуска |
| `sharpe_val` | +0.0538 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3518 | Calmar там же |
| `mdd_val` | +0.3630 | максимальная просадка там же |
| `b2_sharpe` | -0.8510 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1025 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0186 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +155.0630 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6386 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_042`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

