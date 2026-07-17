# Phase 4: Пулы сидов Alpha158 / Alpha101 / Alpha191 - Context

**Gathered:** 2026-07-17
**Status:** Ready for planning
**Source:** Прямое ТЗ пользователя (команда /gsd:plan-phase 2026-07-17), экспресс-путь без discuss-phase

<domain>
## Phase Boundary

Реализовать на Python три канонических пула сид-факторов поверх нашей панели MOEX и сделать их доступными эволюции в формате initial_programs: Alpha158 (qlib), Alpha101 (Kakushadze), Alpha191 (GTJA). Фаза заканчивается валидационным отчётом, подтверждающим, что все формулы перенесены корректно и валидны на Python (требование пользователя, дословно: «В КОНЦЕ ПРОВЕРЬ ЧТО ВСЕ ФАКТОРЫ КОРРЕКТНО ПЕРЕНЕСЕНЫ И ВАЛИДНЫ НА ПИТОНЕ!»).

</domain>

<decisions>
## Implementation Decisions

### Источники формул (заданы пользователем, locked)
- Alpha158: определения признаков из `Alpha158DL.get_feature_config()` в https://github.com/microsoft/qlib/blob/main/qlib/contrib/data/loader.py
- Alpha101: статья Kakushadze, arXiv:1601.00991 (PDF https://arxiv.org/pdf/1601.00991)
- Alpha191 (GTJA) + референс-реализации Alpha101 и Alpha191: https://github.com/wpwpwpwpwpwpwpwpwp/Alpha-101-GTJA-191 (файлы `GTJA_Alpha191.py`, `101Alpha_code_1.py`, `101Alpha_code_2.py`, оба PDF)

### Обязательный финальный шаг (locked)
- Проверка переноса: каждая формула каждого пула исполняется на реальной панели; по каждой вердикт; ошибок исполнения ноль; выборочная сверка значений с референс-реализациями

### Claude's Discretion
- Раскладка модулей (например `src/seed_pools/` или подпакет в `src/alpha_factors/`), при соблюдении запрета на правки `src/gigaevo_core/gigaevo/` (frozen core-v1)
- Переиспользование операторной библиотеки `src/alpha_factors/helper.py` (RANK, ZSCORE и прочие ALL-CAPS операторы) или отдельный операторный модуль пулов
- Политика адаптации: бенчмарк-зависимые формулы Alpha191 на IMOEX; поля, отсутствующие в панели (amount, turnover, industry) — политика inapplicable с поимённой фиксацией; допуски сверки с референсом
- Формат генерации сидов: скрипт, порождающий файлы initial_programs-контракта `entrypoint(panel) -> factor`, и способ выбора подмножеств

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Контракт сида и операторы
- `src/alpha_factors/initial_programs/` — формат сид-файлов (60 действующих сидов, `seed_<N>_<short_name>.py`, контракт `entrypoint(panel) -> factor`)
- `src/alpha_factors/helper.py` — действующая операторная библиотека (ALL-CAPS операторы)
- `src/alpha_factors/validate.py` — что случается с фактором после entrypoint (метрики, сентинелы)

### Данные
- `src/foundation/panel_loader.py`, `src/foundation/splits.py` — схема панели, партиции, физический замок ALPHA_PARTITION
- `data/panel/` — паркеты train/val/test (какие колонки реально есть — проверить)

### Карта кодовой базы и конвенции
- `.planning/codebase/ARCHITECTURE.md`, `.planning/codebase/CONVENTIONS.md`, `.planning/codebase/TESTING.md`
- `CLAUDE.md` — контекст проекта и запреты (frozen core)

### Фон
- `docs/factor_evolution_fitness_benchmarks.md` — обзор литературы: Alpha101/Alpha158/Alpha360 как стандартные библиотеки-бейзлайны в статьях

</canonical_refs>

<specifics>
## Specific Ideas

- Пользовательская формулировка задачи: «добавь на питоне реализацию 3 пулов сидов изначальных: Alpha158, Alpha101, Alpha191 (GTJA)» с точными ссылками на источники (см. Decisions)
- Alpha158 в qlib описан выражениями (KBAR/ROC/MA/STD/BETA/RSQR/RESI/MAX/MIN/QTLU/QTLD/RANK/RSV/IMXD/CORR/CORD/CNTP/CNTN/CNTD/SUMP/SUMN/SUMD/VMA/VSTD/WVMA/VSUMP/VSUMN/VSUMD с окнами 5/10/20/30/60) — переносить семейства параметризованно, не копипастой 158 строк
- Alpha191: часть формул использует BANCHMARKINDEX (в оригинале CSI300) — адаптация на IMOEX; поля VWAP/AMOUNT сверить с нашей панелью
- Референс-репозиторий использует pandas; наша панель мульти-индексная — потребуется адаптер представления данных

</specifics>

<deferred>
## Deferred Ideas

- Подключение новых пулов как активных сидов в боевой эксперимент (отдельное решение с выбором подмножества и бюджетом прогона; фаза поставляет пулы, скрипт генерации и отчёт)
- Отбор топ-подмножества пулов по IC на train для сокращённого сид-набора (после валидации переноса)

</deferred>

---

*Phase: 04-alpha158-alpha101-alpha191*
*Context gathered: 2026-07-17 via user instruction express path*
