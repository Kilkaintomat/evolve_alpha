# Фактор `92c4be09` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_045`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#45 (Kakushadze 2016): (-1 * ((rank((sum(delay(close, 5), 20) / 20)) * correlation(close, volume, 2)) * rank(correlation(sum(close, 5), sum(close, 20), 2)))).

Data: close, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    p1 = RANK(TS_SUM(SHIFT(c, 5), 20) / 20)  # ранг среднего лаг-close
    cv2 = c.rolling(2, min_periods=2).corr(v, pairwise=False)  # 2-дн. корр. close/volume (окно<5)
    s5 = TS_SUM(c, 5)
    s20 = TS_SUM(c, 20)
    ccorr2 = s5.rolling(2, min_periods=2).corr(s20, pairwise=False)  # 2-дн. корр. сумм (окно<5)
    return -1.0 * (p1 * cv2 * RANK(ccorr2))  # связь уровня цены, корреляций цена/объём и краткосрочных сумм
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -7.7558 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2879 | она же до штрафа за оборот |
| `rank_ic` | -0.0029 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.7516 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0515 | RankICIR на окне допуска |
| `sharpe_val` | +0.1954 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0421 | Calmar там же |
| `mdd_val` | +0.4588 | максимальная просадка там же |
| `b2_sharpe` | -10.9155 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.9225 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0211 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2987.1 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.0143 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9631 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_045`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

