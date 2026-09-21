# Рефакторинг-разбор кода трёх задач

**Дата:** 2026-08-31. **Код не тронут** — файл содержит только адреса и цитаты.

> **Поправки после независимой сверки с кодом (2026-08-31).** Документ прошёл
> перепроверку: около полусотни утверждений сличены с исходниками, два численных
> результата (P-1, P-2) воспроизведены заново. Исправлено пять неверных утверждений
> (D-2 про `ic_series`, R-4 про панель холдаута, D-5 про адрес `block=20`, P-3 про
> число непокрытых модулей, T-11 про сопоставление порогов), три находки дополнены
> расхождениями, которые первые проходы не заметили (D-2, I-2, R-10), и выправлено
> сползание номеров строк примерно в дюжине ссылок. Места правок помечены курсивным
> абзацем «**Поправка:**». Остальное подтвердилось, включая охват 9237 строк, всю
> таблицу длин функций с глубинами, все пять реализаций `sha256`, все 14 строчных
> вхождений `chatgpt` с разбивкой 3/11 и все цитаты из `PLAN.md` по указанным строкам.

## Чем разбирали

В скиллах проекта и в claude.ai ничего для рефакторинга не нашлось (`code-review`
ищет баги в диффе, `simplify` правит код — запрещено условием). Взят самый звёздный
из публичных: **`refactor` из [github/awesome-copilot](https://github.com/github/awesome-copilot)**
(38k звёзд, 21k установок, [карточка](https://claudemarketplaces.com/skills/github/awesome-copilot/refactor)).
Скилл задаёт десять категорий запахов и пять шагов процесса; разбор идёт по ним.

Метод: метрики по AST (длина функций, число параметров, глубина вложенности),
детектор дублирования нормализованными окнами по 6 строк, поиск мёртвого кода по
счётчику упоминаний, затем чтение горячих мест руками.

**Охват:** 9237 строк — `research/features_k/scripts`, `research/walkforward/src`,
`research/seed_stability/scripts`, `scripts/exp33_*`, `scripts/exp34_*`,
`scripts/exp35_*`, `src/factor_lab`.

**Что НЕ попало в находки, хотя детектор подсветил:** блоки `except Exception` в
[run_topk_ablation.py:313](../research/features_k/scripts/run_topk_ablation.py#L313),
[seed_overfit_analysis.py:405](../research/seed_stability/scripts/seed_overfit_analysis.py#L405),
[runner.py:201](../research/walkforward/src/runner.py#L201) — они пишут в журнал
ошибок и продолжают прогон, это осознанный контракт («упавший арм записывается и
выбывает из таблицы»), а не проглатывание.

---

## Сводка

| № | Находка | Категория скилла | Важность |
|---|---|---|---|
| D-5 | Длина блока бутстрапа расходится: 20 / 21 / 63 | Duplication | **высокая — числа** |
| D-2 | Дневной IC написан трижды и в двух копиях из трёх это не Spearman | Duplication | **высокая — числа** |
| D-1 | `equal_rank` в четырёх экземплярах с разной обработкой NaN | Duplication | **высокая — числа** |
| I-1 | Приватная `_fit_predict` импортируется через три границы модулей | Inappropriate Intimacy | высокая |
| D-3 | Метки ранжирования — четыре копии | Duplication | средняя |
| D-4 | `sha256` — пять реализаций | Duplication | средняя |
| L-1…L-5 | Пять функций длиннее 190 строк | Long Methods | средняя |
| G-1, G-2 | `Ctx` на 16 полей; `phase2_lib` делает всё | God Object | средняя |
| M-1…M-3 | `MIN_TRAIN_ROWS`, эпсилоны, число градаций | Magic Values | средняя |
| P-1, P-2 | 8 и 7 позиционных параметров | Parameter Bloat | низкая |
| N-1 | Вложенность 6 в трёх `main` | Nested Conditionals | низкая |
| X-1 | Три неиспользуемые функции | Dead Code | низкая |
| I-3 | `sys.path.insert` в 23 файлах вместо пакетов | Inappropriate Intimacy | низкая |

Три верхние находки — того же класса, что расхождение гиперпараметров, которое
чинили поправкой А-2: одно имя, разные вычисления, числа несравнимы между контурами.

---

## Duplication

### D-5. Длина блока бутстрапа расходится втрое. Важность: высокая

Блочный бутстрап реализован трижды, и ключевой параметр — длина блока, то есть
предполагаемый горизонт автокорреляции, — везде свой:

```
scripts/exp33_feature_sets.py:128          BOOT_BLOCK = 20   ← exp33, exp34
src/factor_research/exp_stats.py:65        block=20 (умолчание ноутбучной функции)
research/walkforward/src/metrics.py:89     block=63     ← walk-forward
research/features_k/scripts/exp_block_bootstrap.py:35   --block default=21
scripts/exp30_extended_rankers_report.py:83   BLOCK_LEN = 21
scripts/ltr_ab_experiment.py:88               BLOCK_LEN = 21
```

*Поправка: первая редакция приписывала «20 у exp33/exp34» умолчанию
`moving_block_bootstrap_diff` в `exp_stats.py:65`. Это неверно — exp33 и exp34 эту
функцию не вызывают вообще. Они зовут `block_index_matrix(..., block=fs.BOOT_BLOCK)`
([exp33_run.py:635](../scripts/exp33_run.py#L635),
[exp33_report.py:118](../scripts/exp33_report.py#L118),
[exp34_run.py:314](../scripts/exp34_run.py#L314)), а `BOOT_BLOCK = 20` объявлен
именованной константой. Величина в таблице верна, источник был указан не тот.*

Все три бутстрапят **дневные** ряды (разность дневных рядов, дневные пути RankIC),
поэтому величины прямо сопоставимы: 20 и 21 бара — это «примерно месяц», 63 — квартал.
От длины блока напрямую зависят ширина доверительного интервала и p-значение. Значит
доверительные интервалы трёх контуров построены при разных предположениях и рядом
в таблице не стоят.

Вторая мина в той же паре — в докстринге:

> [src/factor_research/exp_stats.py:66-71](../src/factor_research/exp_stats.py#L66)
> «Годовая нормировка вшита в функцию, поэтому для RankIC ноутбук делил результат
> обратно на ANN. exp33 вместо этого пользуется парой `block_index_matrix` +
> `block_bootstrap_mean`, где нормировки нет вовсе.»

То есть в одном модуле две ветки бутстрапа с разной нормировкой, и какая из них
применена, видно только по тому, какую функцию вызвали.

**Куда:** одна реализация в `factor_lab/stats.py`, длина блока — обязательный
аргумент без умолчания, чтобы её нельзя было унаследовать молча. Нормировка —
отдельным явным шагом, а не «вшитой».

*Поправка: половина этого рецепта уже исполнена там, где важнее всего.
[exp_stats.py:91](../src/factor_research/exp_stats.py#L91) объявляет
`block_index_matrix(n, *, block, n_boot, seed)` — `block` keyword-only и без
умолчания, унаследовать его молча нельзя. Умолчание `block=20` осталось только у
замороженной ноутбучной `moving_block_bootstrap_diff`, которую переписывать
запрещено. Реальная работа сводится к трём внешним контурам (`metrics.py:89`,
`exp_block_bootstrap.py:35`, две `BLOCK_LEN = 21`) и к решению, какой горизонт
автокорреляции считать общим.*

### D-2. Дневной IC написан трижды, и это не одна и та же величина. Важность: высокая

Одна и та же векторизованная схема (`reduceat` по границам дней, центрирование,
`den > 1e-18`):

```
research/walkforward/src/model_adapters.py:46-66   _daily_spearman_matrix()
research/features_k/scripts/run_topk_ablation.py:253-262
research/features_k/scripts/exp_pnl_diagnostics.py:86-95
```

При этом в общем слое уже есть [src/factor_research/ic_metrics.py:125](../src/factor_research/ic_metrics.py#L125)
`ic_series(factor, resid_fwd_return, method="spearman")` — им пользуется боевой
`Combiner`.

*Поправка: первая редакция утверждала, что «ни один из трёх исследовательских
контуров его не зовёт». Это неверно. `features_k` зовёт его дважды —
[phase2_lib.py:213](../research/features_k/scripts/phase2_lib.py#L213) (функция
`daily_ic` целиком является обёрткой вокруг него) и
[precheck_turnover.py:354](../research/features_k/scripts/precheck_turnover.py#L354);
зовёт и [exp33_run.py:188](../scripts/exp33_run.py#L188). Верное утверждение уже:
канон существует и им пользуются, но три перечисленных выше векторизованных копии
живут рядом с ним и не сверены ни с ним, ни между собой. Следствие для T-4 —
см. поправку там.*

Копии отличаются деталями, которые меняют результат, и отличий два, а не одно:

1. **Отсечение коротких дней.** `model_adapters.py:65` выбрасывает дни короче пяти
   имён (`out[counts < 5] = np.nan`), две другие копии такого отсечения не делают.
2. **Это вообще не одна и та же статистика.** *(добавлено при перепроверке)*
   `model_adapters.py:56` ранжирует таргет внутри дня
   (`y_rank = pd.Series(y).groupby(dates).rank(pct=True, method="average")`) и потом
   коррелирует ранги с рангами — настоящий Spearman. А
   `run_topk_ablation.py:255` и `exp_pnl_diagnostics.py:89` центрируют **сырой**
   таргет (`yc = y_tr - подневное среднее y_tr`) и не ранжируют его никогда, то есть
   считают корреляцию Пирсона ранга фактора против сырой доходности. Назначение у
   обеих величин одно — веса ICIR для `ic_blend`, — а величины разные. Это
   расхождение крупнее отсечения по пяти именам, и заголовок «дневной Spearman IC
   написан трижды» для двух копий из трёх неточен.

**Куда:** одна функция в `factor_lab`, отсечение коротких дней — явный параметр,
ранжирование таргета — тоже явный параметр (или решение, что Spearman здесь
обязателен, и тогда две копии из трёх считали не то). Заодно проверить, совпадает ли
она с `ic_metrics.ic_series`; если да — оставить только `ic_series`.

### D-1. `equal_rank` в четырёх экземплярах. Важность: высокая

```
scripts/run_stage3.py:143-157          сумма центрированных pct-rank, обычное сложение
scripts/exp33_run.py:251-265           то же, но add(fill_value=0.0) + fillna(0.0)
research/walkforward/src/model_adapters.py:104-106   x_test.mean(axis=1)
research/features_k/scripts/run_topk_ablation.py:58-59   x_va.mean(axis=1)
```

Математика одна, но первые две расходятся на NaN: `exp33_run` трактует пропуск
фактора как нулевой вклад, `run_stage3` в той же ситуации даёт NaN на всю клетку.
Комментарий в `exp33_run.py:255-257` честно отмечает, что на полном наборе K=347
обе операции холостые, — то есть расхождение выстрелит именно на урезанных наборах,
ради которых задача про число фичей и затевалась.

**Куда:** `factor_lab/composites.py`, обработка пропусков — один явный параметр.

### D-3. Метки ранжирования — четыре копии. Важность: средняя

Идентичная строка плюс обвязка из группировки по дням:

```
research/walkforward/src/model_adapters.py:69-72
research/features_k/scripts/run_topk_ablation.py:247-249
research/features_k/scripts/exp_seed_stability.py:62-64
research/features_k/scripts/exp_pnl_diagnostics.py:81-83
```

```python
pct = pd.Series(y).groupby(dates, sort=False).rank(pct=True, method="first").to_numpy()
labels = np.clip((np.nan_to_num(pct, nan=0.5) * 5.0).astype(int), 0, 4)
```

Только версия в `model_adapters.py:73-80` дополнительно проверяет, что групп не
меньше 100 и в каждой есть хотя бы две градации. Остальные три копии те же входы
не проверяют.

### D-4. `sha256` — пять реализаций. Важность: средняя

```
research/features_k/scripts/phase2_lib.py:78          sha256_file
research/seed_stability/scripts/seed_overfit_analysis.py:31   sha256
research/walkforward/src/runner.py:24                 sha256
research/walkforward/src/final_manifest.py:23         sha256
scripts/exp33_feature_sets.py:140,148                 sha256_file, sha256_text
```

Четыре из них считают хеш файла, пятая (`sha256_text`) — хеш строки. Здесь важна не экономия строк: на этих хешах стоят
манифесты предрегистраций, и пять независимых реализаций — пять мест, где может
разойтись, скажем, размер читаемого блока.

### D-6. Пролог экспериментальных скриптов скопирован четыре раза. Важность: низкая

Одинаковый блок «argparse → mkdir → `started = time.time()` → чтение трёх parquet»:

```
research/features_k/scripts/exp_block_bootstrap.py:33-45
research/features_k/scripts/exp_factor_turnover.py:31-42
research/features_k/scripts/exp_model_comparison.py:41-52
research/features_k/scripts/exp_pnl_diagnostics.py:50-61
```

---

## Long Methods

Скилл ставит порогом «функция должна делать одно». Пять нарушителей за 190 строк:

| Функция | Строк | Глубина | Что смешано |
|---|---|---|---|
| [stage2_threshold_sensitivity_report.py:228](../scripts/stage2_threshold_sensitivity_report.py#L228) `build_report` | 292 | 0 | перекладывание таблиц (pivot/slice) и вёрстка markdown в одном теле |
| [precheck_turnover.py:293](../research/features_k/scripts/precheck_turnover.py#L293) `main` | 235 | 5 | разбор аргументов, загрузка, счёт, запись |
| [seed_overfit_analysis.py:165](../research/seed_stability/scripts/seed_overfit_analysis.py#L165) `build_tables` | 226 | 3 | все таблицы отчёта одной функцией |
| [exp33_run.py:509](../scripts/exp33_run.py#L509) `run_z0` | 216 | 3 | преднастройка, диагностики, публикация артефактов |
| [run_topk_ablation.py:195](../research/features_k/scripts/run_topk_ablation.py#L195) `main` | 193 | 4 | сборка данных, цикл по армам, журнал ошибок, запись |

Отдельно [run_topk_ablation.py:46](../research/features_k/scripts/run_topk_ablation.py#L46)
`_fit_predict` — 145 строк, девять веток `if model == ...` (семь верхнего уровня плюс вложенная пара ridge/elasticnet). Скилл прямо предлагает
здесь «Replace Conditionals with Polymorphism»: реестр `factor_lab.arms` уже знает
`kind` и `library` каждого арма, так что диспетчер сводится к таблице
«арм → конструктор + сборщик диагностики».

Ещё девять функций в диапазоне 87–161 строка — список в приложении.

---

## God Object

### G-1. `Ctx` — 16 полей, два из них ленивые кэши

[scripts/exp33_run.py:95](../scripts/exp33_run.py#L95) — датакласс, в котором лежат
панель, две её нарезки, форварды, четыре набора дат, вайды, идентификаторы, знаки,
источники знаков, армы, отпечаток библиотеки и два скрытых кэша (`_x_all`, `_xy_fit`).
Через него ходит весь прогон.

Естественный разрез — три объекта: данные панели, библиотека факторов, конфигурация
прогона. Тогда видно, какая стадия чего касается; сейчас любая функция получает всё.

### G-2. `phase2_lib` — общий модуль на 403 строки

[research/features_k/scripts/phase2_lib.py](../research/features_k/scripts/phase2_lib.py)
задаёт партиции и переменные окружения на импорте (строки 29-31), грузит панель,
считает метрики, строит композиты, стережёт закрытую партицию и хранит реестр
моделей. Любой импортёр получает побочный эффект на переменных окружения — а
импортируют его и `features_k`, и `seed_stability`.

---

## Magic Values

**M-1.** `MIN_TRAIN_ROWS` объявлен четыре раза, и одно значение выбивается:

```
research/features_k/scripts/run_topk_ablation.py:27    50
research/walkforward/src/model_adapters.py:11          50
src/factor_portfolio/combiner.py:22                    50  (_MIN_TRAIN_ROWS)
scripts/exp30_extended_rankers.py:104                  200
```

**M-2.** Эпсилоны `1e-12` и `1e-18` рассыпаны примерно пятнадцатью литералами по
`phase2_lib.py`, `run_topk_ablation.py`, `exp_pnl_diagnostics.py`,
`model_adapters.py`. Означают три разные вещи: «вес считаем нулевым», «знаменатель
корреляции считаем нулевым», «сигма считается вырожденной». Одинаковые числа для
разных решений.

**M-3.** Число градаций релевантности зашито тройкой литералов `5.0`, `0`, `4` в
каждой из четырёх копий D-3 — при изменении числа градаций править надо в четырёх
местах, и ничто не свяжет их между собой.

---

## Parameter Bloat

```
research/features_k/scripts/run_topk_ablation.py:46
    _fit_predict(model, x_tr, y_tr, x_va, groups, labels, icir=None, seed=0)   — 8

research/features_k/scripts/recalc_elasticnet_one_feature.py:29
    _fit_predict_one_feature(...)                                              — 8

research/walkforward/src/path_assembler.py:79
    build_primary_outputs(...)                                                 — 7
```

`groups`, `labels` и `icir` нужны не всем армам: `groups`/`labels` — только
ранжирующим, `icir` — только `ic_blend`. Скилл предлагает «Introduce Parameter
Object»: один объект обучающей выборки вместо шести позиционных аргументов.

---

## Inappropriate Intimacy

### I-1. Приватная функция как публичный API трёх модулей. Важность: высокая

```
research/features_k/scripts/exp_pnl_diagnostics.py:23   from run_topk_ablation import _fit_predict
research/features_k/scripts/exp_seed_stability.py:21    from run_topk_ablation import _fit_predict
research/seed_stability/scripts/run_seed_paths.py:21    from run_topk_ablation import _fit_predict
```

Подчёркивание в имени означает «внутреннее, менять свободно», а на деле от неё
зависит вся задача про сиды. Любая правка сигнатуры ломает третий контур молча.
Это же место — причина, по которой `seed_stability` вообще лезет в чужую папку
через `sys.path`.

### I-2. Приватная функция чужого модуля

[scripts/run_stage3.py:54](../scripts/run_stage3.py#L54) —
`from factor_portfolio.combiner import _xs_zscore`, используется на строках 162 и 181.
Если `_xs_zscore` нужен снаружи — он не приватный, и подчёркивание врёт.

*Поправка: импортёров не два, а пять, и два из неназванных — внутри целевого набора:*

```
scripts/run_stage3.py:54
scripts/dual_rank_combiners_wf.py:89
scripts/series_combiners_wf.py:96
scripts/exp33_run.py:515          ← в охвате разбора
scripts/exp34_selectors.py:60     ← в охвате разбора
```

*Последний особенно показателен: `exp34_selectors.corr_fit` строит на нём всю
корреляционную матрицу отбора (см. P-2). Приватная функция боевого комбайнера держит
на себе главную структуру эксперимента про разнообразие.*

### I-3. `sys.path.insert` вместо пакетов

23 файла целевого набора правят `sys.path` на импорте. Следствия видны: контур
`seed_stability` не импортируется без `features_k`, порядок вставок влияет на то,
какой модуль найдётся первым, а переезд папки ломает пути молча — именно это и
случилось при переименовании 2026-08-31 в
[research/walkforward/src/data_adapter.py:16](../research/walkforward/src/data_adapter.py#L16),
где корень репозитория выводился цепочкой `.parent`.

---

## Nested Conditionals

Глубина вложенности 6 (скилл рекомендует guard clauses и ранние возвраты):

```
research/features_k/scripts/exp_seed_stability.py:27    main    104 строки
research/seed_stability/scripts/run_seed_paths.py:55    main    134 строки
scripts/exp34_run.py:360                                main     37 строк
```

Глубина 5: [precheck_turnover.py:293](../research/features_k/scripts/precheck_turnover.py#L293),
[runner.py:89](../research/walkforward/src/runner.py#L89),
[model_adapters.py:90](../research/walkforward/src/model_adapters.py#L90),
[stage2_threshold_sensitivity.py:308](../scripts/stage2_threshold_sensitivity.py#L308).

---

## Dead Code

Определены, но не вызываются нигде в дереве (включая тесты):

```
research/features_k/scripts/phase2_lib.py:258        composite_turnover()
research/walkforward/src/portfolio_adapter.py:45     run_secondary_b2()
research/walkforward/src/portfolio_adapter.py:49     decision_to_realization_dates()
```

Перед удалением стоит убедиться, что они не звались из ноутбуков в `notebooks/`
или из выгрузок — детектор их не читал.

---

## Primitive Obsession

Армы, наборы фичей и атомы описываются словарями с ожидаемыми ключами:
`{"kind":…, "params":…, "influence":…}` в `scripts/exp33_feature_sets.py`,
`{"models": {…}}` в `research/walkforward/manifests/model_specs.json`,
записи наборов в `exp33_feature_sets.py:_record`. Опечатка в ключе даёт `KeyError`
в середине многочасового прогона, а не при старте.

Дешёвая мера без переписывания: валидировать словари на входе в прогон (в проекте
уже принят pydantic — см. `src/gigaevo_core`), тогда падение случается на первой
секунде.

---

## План рефакторинга

Порядок по пяти шагам скилла: сначала то, что защищает числа, потом то, что
защищает читателя. Шаг «Prepare» у скилла обязателен — тесты и коммит-база; у
целевого кода тестов почти нет, кроме `research/walkforward/tests` (24 штуки),
поэтому характеризационные тесты идут первым пунктом, а не последним.

**Этап 0. Характеризационные тесты.** Зафиксировать на маленькой синтетической
панели текущие выходы `equal_rank`, дневного Spearman IC, меток ранжирования и
бутстрапа — по одному тесту на каждую из четырёх копий. Без них любой шаг ниже
неотличим от изменения результатов. Это же вскроет, какие копии уже расходятся.

**Этап 1. Три находки, влияющие на числа** — D-5, D-2, D-1. Каждая переносится в
`factor_lab` одной функцией, спорное поведение (длина блока, отсечение коротких
дней, обработка пропусков) становится обязательным аргументом без умолчания.
Ожидаемый побочный эффект: часть опубликованных чисел окажется несравнимой — это
надо зафиксировать поправкой к протоколу, как сделано для армов в А-2.

**Этап 2. I-1.** `_fit_predict` переезжает в `factor_lab/arms.py` как публичная
функция и теряет подчёркивание; три контура импортируют её оттуда, а не друг из
друга. После этого `seed_stability` перестаёт зависеть от `features_k`, и
`sys.path`-хаки в трёх файлах уходят сами.

**Этап 3. D-3, D-4, M-1** — механические переносы в общий слой, поведение не
меняется, риск нулевой.

**Этап 4. Длинные функции.** Начать с `_fit_predict` (145 строк, 8 веток) — он
превращается в таблицу армов и снимает заодно P-1. Затем `build_report` (292) —
разделить подготовку таблиц и вёрстку. Остальные три `main` — по мере того, как
их придётся править.

**Этап 5. Мёртвый код и упаковка.** X-1 удалить; `research/*` сделать
устанавливаемыми пакетами, чтобы снять I-3.

Этапы 0-2 закрывают все находки с пометкой «числа». Этапы 3-5 — читаемость, их
можно делать по одному между экспериментами.

---

## Приложение: полный список функций свыше 60 строк

```
292  scripts/stage2_threshold_sensitivity_report.py:228   build_report
235  research/features_k/scripts/precheck_turnover.py:293  main
226  research/seed_stability/scripts/seed_overfit_analysis.py:165  build_tables
216  scripts/exp33_run.py:509                              run_z0
193  research/features_k/scripts/run_topk_ablation.py:195  main
185  scripts/exp34_report.py:69                            build
161  scripts/exp33_report.py:248                           build_report
158  research/features_k/scripts/summarize_topk.py:26      main
158  research/features_k/scripts/split_val_v1v2.py:47      main
145  research/features_k/scripts/run_topk_ablation.py:46   _fit_predict
137  scripts/exp33_run.py:862                              run_stage
134  research/seed_stability/scripts/run_seed_paths.py:55  main
131  research/walkforward/src/runner.py:89                 run
104  research/features_k/scripts/exp_seed_stability.py:27  main
102  scripts/exp35_holdout_k.py:93                         main
101  research/features_k/scripts/build_feature_sets.py:79  main
 99  research/features_k/scripts/exp_block_bootstrap.py:32 main
 99  scripts/exp35_arms.py:44                              main
 96  research/features_k/scripts/exp_factor_turnover.py:31 main
 87  research/features_k/scripts/exp_pnl_diagnostics.py:50 main
 78  research/walkforward/src/model_adapters.py:90         fit_predict
 77  research/walkforward/src/metrics.py:235               write_development_report
```

---

# Второй проход: чтение кода

Первый проход был инструментальный — AST-метрики, окна дублирования, счётчик
упоминаний. Такие детекторы находят только то, что в них заложено: длину функций,
вложенность, текстовые повторы. Логику они не читают, поэтому всё, что ниже, они
пропустили. Здесь — то, что видно только глазами.

## Сводка второго прохода

| № | Находка | Важность |
|---|---|---|
| R-2 | «V1/V2» означает разное в пайплайне и в исследованиях | **высокая** |
| R-6 | `nested_stage2` управляет `run_stage2`, подменяя его глобальные переменные | **высокая** |
| R-1 | В одном файле граница TRAIN из канона, границы VAL — литералами | **высокая** |
| R-4 | Защита закрытой партиции срабатывает только на имя `test.parquet` | **высокая** |
| R-10 | Пропуск фактора молча становится медианным рангом | средняя |
| R-5 | Порядок «bootstrap → импорты» держится на докстринге | средняя |
| R-12 | В `Ctx` два по-разному построенных таргета | средняя |
| R-13 | Код факторов исполняется в основном процессе, без изоляции | средняя |
| R-9 | `boundary_skip_bars` пересобирается вручную | средняя |
| R-3 | `SIM_START` импортирован и тут же продублирован литералом | низкая |
| R-8 | Пятая реализация центрированного pct-rank | низкая |
| R-11 | Один инвариант проверяется дважды, один раз литералом | низкая |
| R-7 | `sys.path` растёт на каждом окне | низкая |
| R-14, R-15 | Квадратичная запись чекпойнта, лишние копии блока фичей | низкая |

---

## Границы окон

### R-2. «V1/V2» означает в репозитории две разные вещи. Важность: высокая

В каноне разбиение отменено. [src/foundation/splits.py:62-69](../src/foundation/splits.py#L62):

> «Разбиение окна допуска на V1 и V2 существовало ради двух аргмаксимумов… Гонка
> убрана (П-21)… окно допуска одно и делить его больше не на что. Константы
> оставлены как псевдонимы всего окна на время перевода стадий; удаляются вместе с
> последним потребителем.»

```python
V1_END   = VAL_END      # 2024-12-31, а не 2023-12-31
V2_START = VAL_START    # 2023-01-01, а не 2024-01-01
```

Последний потребитель уже ушёл: `V1_END` и `V2_START` не импортирует никто, а
[tests/test_final_review_fixes.py:146](../tests/test_final_review_fixes.py#L146)
прямо запрещает их использовать. То есть это мёртвые константы с именами, которые
означают противоположное тому, что читатель ожидает: `V1_END` — это конец V2.

При этом шесть файлов исследований строят собственный V1/V2 по календарным годам:

```
research/features_k/scripts/split_val_v1v2.py:20        V1_YEAR, V2_YEAR = 2023, 2024
research/features_k/scripts/exp_model_comparison.py
research/features_k/scripts/exp_block_bootstrap.py
research/features_k/scripts/exp_pnl_diagnostics.py
research/features_k/scripts/exp_seed_stability.py
research/seed_stability/scripts/seed_overfit_analysis.py:110-111, 367-368
```

Разбиение само по себе законно — временной холдаут внутри VAL контурам нужен. Плохо
то, что оно определено шестью независимыми литералами и что рядом живут одноимённые
константы канона с обратным смыслом. Любой, кто напишет `from foundation.splits
import V1_END`, получит не то, что имеет в виду, и ошибка будет молчаливой.

**Куда:** удалить `V1_END`/`V2_START` (потребителей ноль); границу исследовательского
холдаута объявить один раз в `factor_lab` под именем, которое не путается с
отменённым разбиением канона.

### R-1. В одном файле половина границ из канона, половина — литералами. Важность: высокая

```
research/features_k/scripts/phase2_lib.py:44   from foundation.splits import TRAIN_END
research/features_k/scripts/phase2_lib.py:74   VAL_START = pd.Timestamp("2023-01-01")
research/features_k/scripts/phase2_lib.py:75   VAL_END   = pd.Timestamp("2024-12-31")
```

`TRAIN_END` в каноне переопределяется переменной окружения
([splits.py:56-58](../src/foundation/splits.py#L56): `_date("ALPHA_TRAIN_END", …)`),
а `VAL_START`/`VAL_END` здесь — литералы. Выставьте `ALPHA_VAL_END` — и граница
обучения в этом файле сдвинется, а граница валидации нет. Разрыв возникнет внутри
одного `PanelBundle`, где `train_mask` строится по импортированной константе
([:164](../research/features_k/scripts/phase2_lib.py#L164)), а `val_mask` — по
литералу ([:165](../research/features_k/scripts/phase2_lib.py#L165)).

Сегодня переменные не выставляются, поэтому расхождения нет. Опасна не текущая
величина, а то, что механизм, созданный именно для сдвига границ, обходит половину
кода молча.

### R-3. Константа импортирована и тут же продублирована

```
research/features_k/scripts/precheck_turnover.py:45   from foundation.splits import SIM_START, TRAIN_END
research/features_k/scripts/precheck_turnover.py:56   FIT_START = pd.Timestamp("2014-01-01")   # это и есть SIM_START
research/features_k/scripts/precheck_turnover.py:89   if dates.min() < pd.Timestamp("2013-01-01")   # это TRAIN_START
research/features_k/scripts/precheck_turnover.py:313  ... < pd.Timestamp("2013-01-01")           # он же ещё раз
```

---

## Защита закрытой партиции

### R-4. Защита срабатывает только на имя файла. Важность: высокая

[research/features_k/scripts/phase2_lib.py:93-101](../research/features_k/scripts/phase2_lib.py#L93):

```python
def forbid_test_parquet() -> None:
    original = pd.read_parquet
    def guarded(path, *args, **kwargs):
        if Path(os.fspath(path)).name.lower() == "test.parquet":
            raise PermissionError("closed partition access forbidden: test.parquet")
        return original(path, *args, **kwargs)
    pd.read_parquet = guarded
```

Три проблемы разом:

1. **Проверяется имя, а не партиция.** Панель холдаута в этом же репозитории лежит в
   `data/panel_holdout_202603_202607/` и содержит `train.parquet`, `val.parquet`,
   `test.parquet` — данные вплоть до 2026-07-31, закрытые по назначению
   (`README.md` той папки: «НЕ ПОДКЛЮЧАТЬ к эволюции, stage2/stage3 и любым
   процедурам отбора»). Охранник пропустит оттуда `train.parquet` и `val.parquet`,
   потому что смотрит только на имя файла, а не на то, из какой панели он взят и
   какие даты в нём лежат. То же для любого будущего среза.

   *Поправка: первая редакция утверждала, что «её файлы не зовутся `test.parquet`, и
   охранник их пропустит». Это неверно и вывернуто наизнанку: `test.parquet` там как
   раз есть, и его-то охранник и поймает — заодно и тогда, когда чтение законно.
   Дыра противоположная и находится в соседних двух файлах той же папки. Вывод
   находки — проверять надо диапазон дат, а не имя — от этого только крепче.*

2. **Глобальная подмена без восстановления.** `pd.read_parquet` подменяется
   насовсем, на весь процесс, включая код, который об этом не знает.
3. **Охрана контурная.** У walk-forward свой механизм
   ([leakage_audit.py:16](../research/walkforward/src/leakage_audit.py#L16),
   дополнительно ловит `test_run` в частях пути), у exp33 — соглашение не выставлять
   `ALPHA_PARTITION`, а exp35 партицию `test` выставляет намеренно
   ([exp35_holdout_k.py:96](../scripts/exp35_holdout_k.py#L96)) — это его задача.

Итог: три разных механизма разной силы и один общий эффект — ощущение защищённости
сильнее самой защиты. Проверять надо диапазон дат прочитанного, а не имя файла;
одной функцией в `factor_lab/guards.py`.

### R-5. Порядок вызовов держится на докстринге. Важность: средняя

[scripts/exp33_run.py:50-56](../scripts/exp33_run.py#L50):

> «Порядок обязателен: `foundation.universe`, `foundation.splits` и
> `factor_portfolio.beta_neutral` читают свои `ALPHA_*` на импорте, поэтому все
> тяжёлые импорты идут ПОСЛЕ этого вызова.»

Документировано честно, и `exp35_holdout_k.py:95-102` порядок соблюдает. Но ничто не
падает при нарушении: импорт просто прочитает не те константы, и прогон посчитает
не то окно без единого сообщения. Проверяемо дёшево — после `bootstrap()` сверить,
что прочитанные модулями значения совпадают с ожидаемыми, как это уже сделано для
`GATE_START` в `nested_stage2.py:157`.

---

## Управление чужой программой

### R-6. `nested_stage2` подменяет глобальные переменные `run_stage2`. Важность: высокая

[research/walkforward/src/nested_stage2.py:152-166](../research/walkforward/src/nested_stage2.py#L152):

```python
import run_stage2
if str(run_stage2.GATE_START.date()) != start:            # ← это хорошо
    raise RuntimeError(...)
run_stage2.EXPERIMENTS = out_root                          # ← а это опасно
run_stage2.gate_panel_name = lambda *_args, **_kw: "train_val"
sys.argv = ["run_stage2.py", *STAGE2_ARGV]
run_stage2.main()
```

Проверил: сейчас это работает. `EXPERIMENTS` читается внутри функций
([run_stage2.py:89](../scripts/run_stage2.py#L89) и
[:619](../scripts/run_stage2.py#L619)), `gate_panel_name` вызывается на
[:353](../scripts/run_stage2.py#L353) — оба через глобальный поиск во время вызова,
так что подмена действует.

Работает по случайности, и цена ошибки высокая:

- достаточно кому-то заинлайнить `EXPERIMENTS / f"exp_{exp_id}"` в
  `ROOT / "experiments" / …` — подмена перестанет действовать, и вложенный Stage-2
  начнёт писать по каждому окну в **боевой** `experiments/`;
- присваивание несуществующему атрибуту не падает: опечатка или переименование в
  `run_stage2` дадут молчаливо неверный прогон, а не ошибку;
- подменённый `gate_panel_name` игнорирует аргументы и всегда возвращает
  `train_val`, то есть глушит логику выбора панели, а не настраивает её.

**Что здесь сделано правильно и стоит сохранить:** строки 157-158 проверяют, что
`ALPHA_GATE_START` действительно применился к импортированному модулю. Это ровно та
проверка, которой не хватает всем остальным подменам.

**Куда:** `run_stage2` должен принимать корень вывода и имя панели аргументами
функции. Тогда вложенный прогон становится обычным вызовом, а не подменой.

### R-7. `sys.path` растёт на каждом окне

`sys.path.insert` стоит внутри `run_window`
([nested_stage2.py:153-154](../research/walkforward/src/nested_stage2.py#L153)),
которая вызывается по одному разу на окно, — путь удлиняется на две записи каждый
раз. Функционально безвредно, но это тот же дефект, что I-3, только в цикле.

---

## Единый счёт: чего не увидел текстовый детектор

### R-8. Пятая реализация центрированного pct-rank

[research/walkforward/src/data_adapter.py:129-131](../research/walkforward/src/data_adapter.py#L129)
`centered_percentile_factor` — та же формула, что в четырёх местах из D-1. Детектор
её не поймал: другая длина и другие имена переменных.

### R-9. `boundary_skip_bars` пересобирается вручную. Важность: средняя

Протокол отдаёт величину именованным свойством
([eval_protocol.py:52-60](../src/foundation/eval_protocol.py#L52)):
`boundary_skip_bars = ic_skip_bars + horizon_bars`. Два контура из четырёх им
пользуются, два собирают формулу заново:

```
research/walkforward/src/data_adapter.py:53   target.shift(-EVAL_PROTOCOL.boundary_skip_bars)
scripts/exp33_run.py:218                      target.shift(-EVAL_PROTOCOL.boundary_skip_bars)
research/features_k/scripts/phase2_lib.py:160 skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
research/features_k/scripts/precheck_turnover.py:347   то же
```

Сегодня значения совпадают. Но `EVAL_PROTOCOL.fingerprint()` — тот самый механизм,
которым доказывают, что стадии считали по одному протоколу, — сверяет параметры
протокола, а не то, как их сложил вызывающий. Ручная копия формулы вне его охвата.

### R-10. Пропуск фактора молча становится медианным рангом. Важность: средняя

[research/walkforward/src/data_adapter.py:149](../research/walkforward/src/data_adapter.py#L149):

```python
return np.nan_to_num(x, nan=0.0), y, index[flat]
```

`x` — центрированные процентильные ранги, поэтому `0.0` означает не «нет данных», а
«ровно медиана среди имён этого бара». Фактор, у которого на этом баре значения нет,
подаётся в модель как нейтральный сигнал. Решение допустимое, но принято молча, ни в
одном имени и ни в одном комментарии не отражено.

*Поправка: первая редакция подавала это как особенность walk-forward и
противопоставляла её «соседним контурам». На деле соглашение разделяет и `features_k`:
[run_topk_ablation.py:238](../research/features_k/scripts/run_topk_ablation.py#L238)
делает ровно то же — `np.nan_to_num(centered.to_numpy(...), nan=0.0)` на
центрированных рангах, ещё до всякой модели. Отличается только exp33:
`exp33_run.py:263` считает пропуск нулевым **вкладом** после умножения на знак и
`1/K`, что не то же самое. То есть развилка проходит не «walk-forward против всех», а
«два контура заполняют дыру медианным рангом, третий — нулевым вкладом», и обе ветви
молчаливы.*

Это продолжение D-1: пока обработка пропусков живёт в четырёх местах, «сколько фичей
оставить» частично измеряет то, как каждый контур заполняет дыры.

### R-12. В `Ctx` лежат два по-разному построенных таргета. Важность: средняя

```
scripts/exp33_run.py:218   fwd     = target.shift(-boundary_skip_bars)              # сдвиг по всей панели
scripts/exp33_run.py:234   fwd_fit = target.loc[fit_dates].shift(-boundary_skip_bars)  # сначала срез, потом сдвиг
```

Порядок во второй строке выбран намеренно — комментарий на
[:232-233](../scripts/exp33_run.py#L232) объясняет, что только так знаки FIT совпадают с
архивными. Утечки здесь нет: срез-затем-сдвиг даёт последним двум барам FIT пустой
таргет вместо реального, то есть сторону осторожности.

Проблема в другом: оба лежат рядом в `Ctx` как `fwd` и `fwd_fit`, и какой из них
брать, решает каждая вызывающая функция. Имена не подсказывают, что различие не в
окне, а в способе построения. Это ровно тот случай, ради которого скилл предлагает
«Introduce Parameter Object»: один конструктор таргета с явным флагом вместо двух
похожих полей god-объекта.

---

## Прочее

### R-13. Код факторов исполняется в основном процессе. Важность: средняя

[research/walkforward/src/data_adapter.py:77-91](../research/walkforward/src/data_adapter.py#L77)
загружает `factor.py` через `importlib` и выполняет `module.entrypoint(panel)` прямо
в процессе исследования. Боевой пайплайн тот же самый код кандидатов исполняет в
изолированном подпроцессе с лимитами памяти и таймаутом
(`PythonCodeExecutor`, см. `CLAUDE.md`). Факторы здесь архивные и просмотренные,
поэтому это осознанный компромисс, — но зафиксировать разницу стоит: зависший или
съевший память фактор здесь роняет весь прогон окна, а не одну оценку.

### R-11. Один инвариант проверяется дважды, один раз литералом

[research/seed_stability/scripts/seed_overfit_analysis.py:72](../research/seed_stability/scripts/seed_overfit_analysis.py#L72)
и [:83](../research/seed_stability/scripts/seed_overfit_analysis.py#L83):

```python
require(len(arms) == 2300, ...)                      # литерал
...
expected_rows = sum(EXPECTED_K_COUNTS.values()) * 20 * len(STOCHASTIC_MODELS)
require(len(arms) == expected_rows, ...)             # вывод из констант
```

Одно и то же условие. При изменении сетки K производная проверка подстроится, а
литеральная упадёт — и упадёт она сообщением про 2300, которое ничего не объясняет.

### R-14, R-15. Эффективность в цикле по сидам

[research/seed_stability/scripts/run_seed_paths.py:157](../research/seed_stability/scripts/run_seed_paths.py#L157)
вызывает `write_checkpoint` после каждого `k`, а тот собирает `pd.DataFrame` из
**всех** накопленных колонок и переписывает parquet целиком. Колонок к концу 2300 —
запись растёт квадратично от числа шагов.

Там же на [:124-125](../research/seed_stability/scripts/run_seed_paths.py#L124)
`stack[columns]` копирует блок фичей заново на каждом `k`, хотя `fit_rows`/`val_rows`
не меняются.

### R-16. Скрипт дописывает протокольный документ

[research/seed_stability/scripts/seed_overfit_analysis.py:39-46](../research/seed_stability/scripts/seed_overfit_analysis.py#L39)
при провале входного контроля дописывает запись в `QUESTIONS.md` — человеческий
документ вне своего каталога вывода. При повторных запусках записи накапливаются
дубликатами. Побочный эффект вычислительного скрипта на документацию.

---

## Что написано хорошо

Обзор, который перечисляет только дефекты, даёт неверную картину. Отмечу образцы,
которые стоит взять за эталон при рефакторинге:

- [research/walkforward/src/cpcv_splitter.py](../research/walkforward/src/cpcv_splitter.py) —
  замороженный датакласс, векторизованное пересечение интервалов через префиксный
  максимум, отдельная `assert_split_invariants` и проверки входа до вычислений.
  Единственный модуль целевого набора, который читается как библиотека, а не как
  скрипт.
- [nested_stage2.py:157-158](../research/walkforward/src/nested_stage2.py#L157) —
  проверка, что переменная окружения действительно применилась к импортированному
  модулю. Ровно та дисциплина, которой не хватает остальным подменам.
- [model_adapters.py:73-80](../research/walkforward/src/model_adapters.py#L73) —
  единственная из четырёх копий подготовки меток, которая проверяет, что групп
  достаточно и в каждой есть хотя бы две градации.
- [exp33_run.py:50-56](../scripts/exp33_run.py#L50) и
  [:232-233](../scripts/exp33_run.py#L232) — неочевидные решения объяснены прямо в
  коде, с причиной. Без этих комментариев обе находки (R-5 и R-12) выглядели бы
  багами.

---

## Что меняется в плане

Второй проход не отменяет план первого, а добавляет к нему нулевой этап и
переставляет приоритеты.

**Новый этап 0а — до всего остального, дёшево и без риска:**

1. Удалить `V1_END`/`V2_START` из `foundation/splits.py` (R-2) — потребителей ноль,
   тест уже запрещает их использовать, а имена вводят в заблуждение.
2. Заменить литералы границ на импорт канона в `phase2_lib.py:74-75` и
   `precheck_turnover.py:56,89,313` (R-1, R-3).
3. Убрать дубль-проверку `2300` (R-11).

Ни один из трёх пунктов не меняет ни одного числа при текущих переменных окружения.

**Этап 1 дополняется:** к D-1 добавляется пятая копия (R-8) и решение про пропуски
(R-10) — обработка NaN должна стать явным параметром одной функции, иначе
«сколько фичей оставить» продолжит частично измерять способ заполнения дыр.

**Этап 2 дополняется:** к `_fit_predict` добавляется `_fit_signs`
(`exp35_holdout_k.py:127`, `exp35_arms.py:73`) — итого две приватные функции,
импортируемые через пять границ модулей.

**Новый этап 2б — развязать `nested_stage2` и `run_stage2` (R-6).** Передавать
корень вывода и имя панели аргументами вместо подмены глобалей. Это единственная
находка обоих проходов, которая может привести к записи в боевой `experiments/`.

**Новый этап 3б — одна защита партиции (R-4, R-5).** Проверять диапазон дат
прочитанного вместо имени файла; после `bootstrap()` сверять применившиеся
константы, как это уже делает `nested_stage2` для `GATE_START`.

---

# Третий проход: статистика и отчёты

Второй проход читал структуру и границы окон. Здесь — то место, где числа
превращаются в выводы: `metrics.py`, `nested_contrast.py`, `path_assembler.py`,
`runner.py`, `exp33_report.py`, `exp34_run.py`, `stage2_threshold_sensitivity.py`.
Находки этого круга опаснее предыдущих: они не мешают читать код, они меняют то,
что написано в отчёте.

## Сводка третьего прохода

| № | Находка | Важность |
|---|---|---|
| T-1 | Две версии дневного RankIC в разных таблицах одного отчёта | **высокая** |
| T-4 | Дневной IC посчитан десятью реализациями; сверена одна пара | **высокая** |
| T-3 | Три реализации BH-FDR плюс Holm — два разных семейства ошибок | **высокая** |
| T-2 | Аннуализация 252 литералом против канонической `ANNUAL_BARS` | **высокая** |
| T-5 | `_sharpe` возвращает 0.0 вместо NaN для вырожденного ряда | средняя |
| T-12 | Пропущенный gross-возврат заполняется нулём | средняя |
| T-7 | Блочный бутстрап вырождается при коротком ряде без предупреждения | латентная |
| T-8 | Геометрия параметризована, ветка WF зашита под N=6 | латентная |
| T-9 | Два смоук-флага связаны через разные выражения | низкая |
| T-10 | `--max-train-dates` обрезает обучение в боевом пути | низкая |
| T-11 | Пороги 504, 50, 0.005 литералами | низкая |

---

## T-1. Две версии дневного RankIC в одном отчёте. Важность: высокая

В [research/walkforward/src/metrics.py](../research/walkforward/src/metrics.py) две
функции считают одну величину по-разному:

```
:20   daily_rank_ic                        день с вырожденным прогнозом ОТБРАСЫВАЕТСЯ (.dropna())
:141  daily_rank_ic_with_degenerate_zero   тот же день получает 0.0 и ОСТАЁТСЯ в ряде
```

Разбор по вызовам:

```
:43   predictive_metrics  → daily_rank_ic                       ← головная таблица моделей
:183  контрасты           → daily_rank_ic_with_degenerate_zero
:281  WF против CPCV      → daily_rank_ic_with_degenerate_zero
:293  то же               → daily_rank_ic_with_degenerate_zero
nested_contrast.py:67     → daily_rank_ic_with_degenerate_zero
```

То есть `rank_ic_mean`, который стоит в таблице напротив модели, и средний IC, по
которому эта модель сравнивается с другой, посчитаны на **разных множествах дат**.
Модель, которая часто выдаёт константный прогноз, в головной таблице выглядит лучше
(её плохие дни выброшены), а в контрастах хуже (те же дни зачтены нулём). Знак
разности между двумя моделями может отличаться между таблицами, и в отчёте нет ни
слова о том, почему.

Показательно, что информация о проблеме уже собирается:
[path_assembler.py:73-75](../research/walkforward/src/path_assembler.py#L73) кладёт в
ту же строку `degenerate_fraction`. Величину измеряют, но два соглашения о её учёте
не сводят.

Побочно: `daily_rank_ic` возвращает ряд после `.dropna()`, а вторая версия — с NaN,
поэтому `n_dates` в головной таблице и длина ряда в контрастах тоже не сопоставимы.

**Куда:** одна функция, обработка вырожденного дня — обязательный аргумент
(`degenerate="drop" | "zero"`), значение записывается в отчёт рядом с числом.

## T-4. Дневной IC посчитан десятью реализациями. Важность: высокая

Во втором проходе я насчитал три. После чтения — двенадцать адресов, из которых две
позиции оказались обёртками (см. поправку ниже), то есть десять реализаций:

```
src/factor_research/ic_metrics.py:125        ic_series                      ← канон, им пользуется Combiner
src/factor_research/ic_metrics.py:130        rank_ic
src/factor_research/exp_stats.py:29          daily_rankic                   ← exp33/exp34
src/factor_portfolio/wf_rankers.py:381       daily_rank_ic_matrix
research/walkforward/src/metrics.py:20       daily_rank_ic                  ← цикл по датам
research/walkforward/src/metrics.py:141      daily_rank_ic_with_degenerate_zero
research/walkforward/src/model_adapters.py:34   daily_icir_weights
research/walkforward/src/model_adapters.py:46   _daily_spearman_matrix      ← векторизованная
research/features_k/scripts/phase2_lib.py:208   daily_ic
scripts/exp34_selectors.py:188               fast_mean_rankic
scripts/exp34_selectors.py:195               fast_rankic_series
scripts/combiners_b2_k3n2_wf.py:182          daily_rank_ic (локальная)
+ встроенные без имени: run_topk_ablation.py:262, exp_pnl_diagnostics.py:95
```

*Поправка: счёт «двенадцать» завышен — две позиции списка не являются
самостоятельными реализациями, а делегируют канону.
[ic_metrics.py:130](../src/factor_research/ic_metrics.py#L130) `rank_ic` — две строки
поверх `ic_series`, а
[phase2_lib.py:208](../research/features_k/scripts/phase2_lib.py#L208) `daily_ic` —
четыре строки, чьё тело целиком есть
`ic_series(frame.loc[val], bundle.forward.loc[val], method="spearman")`. Независимых
реализаций **десять**, и это ровно то место, где рушится утверждение D-1-редакции
«канон никто не зовёт»: `phase2_lib` его как раз зовёт. Вывод находки от десяти
вместо двенадцати не меняется — десять независимых наборов решений о вырожденных
днях и пропусках остаются десятью.*

Внутри одного walk-forward — четыре: медленный цикл по датам для отчётных метрик и
векторизованная схема для обучения весов. Числа, по которым модель обучалась, и
числа, которыми её отчитали, приходят из разных функций.

**Сверена ровно одна пара из двенадцати.** [exp34_run.py:110-125](../scripts/exp34_run.py#L110)
перед экспериментом гоняет гейт паритета: `fast_rankic_series` против
`exp_stats.daily_rankic` на одном композите, допуск `1e-12`. Это правильный способ
держать быструю копию — но он применён к одной паре, а остальные десять никем ни с
чем не сверены.

**Куда:** одна реализация в `factor_lab`, быстрые варианты допустимы только с таким
же гейтом паритета, как в exp34.

## T-3. Три реализации BH-FDR и четвёртая поправка — Holm. Важность: высокая

```
src/factor_research/pool.py:174     bh_fdr(pvals, q=0.10, m=None)   ← m задаётся явно
src/ts_alpha/metrics.py:117         bh_fdr(pvals, alpha=0.05)       ← другая сигнатура
scripts/exp33_report.py:220         bh_fdr(frame, q=0.05)           ← m = число строк семьи
research/walkforward/src/metrics.py:124   holm_adjust(pvalues)      ← FWER, не FDR
```

Два разных уровня по умолчанию (`q=0.10` против `0.05`) и, что важнее, **два разных
семейства ошибок**: исследования по числу фичей контролируют FDR, walk-forward
контролирует FWER методом Холма. Holm строго консервативнее BH, поэтому один и тот
же контраст может быть «значимым» в отчёте exp33 и незначимым в отчёте walk-forward
без единого расхождения в данных.

Отдельно про параметр `m`. Докстринг канонической реализации
([pool.py:175-178](../src/factor_research/pool.py#L175)) специально предупреждает,
что множественность считается по числу **испробованных** программ, а не выживших
(П-11б). А `scripts/stage2_threshold_sensitivity.py` — тот самый скрипт, который
мерил чувствительность порогов, — показал, что выбор `m` (`submitted` / `clusters` /
`programs`) меняет число допущенных факторов. То есть проект уже знает, что этот
параметр решает исход, и при этом имеет три реализации, где он задаётся по-разному.

**Куда:** одна реализация; семейство ошибок (FDR или FWER), уровень и способ счёта
`m` — явные аргументы, попадающие в отчёт вместе с результатом.

## T-2. Аннуализация зашита числом 252. Важность: высокая

```
research/walkforward/src/metrics.py:60    sharpe = net.mean()/sd*math.sqrt(252)
research/walkforward/src/metrics.py:61    years  = len(net)/252.0
research/walkforward/src/metrics.py:163   _sharpe: ... *math.sqrt(252)
```

В каноне это переменная:
[src/foundation/annualization.py:13](../src/foundation/annualization.py#L13)
`ANNUAL_BARS = float(os.environ.get("ALPHA_ANNUAL_BARS", "252"))`, и её докстринг
прямо говорит, что часовой контур ставит 2458. `phase2_lib` канон импортирует,
walk-forward — нет.

Последствие при часовом контуре: Sharpe в walk-forward занижен примерно в 3.1 раза
(√2458/√252), `years` завышены в 9.75 раза, а через `years` искажается CAGR и,
следовательно, Calmar. Молча, без единого предупреждения.

**Ловушка при исправлении:** число 252 в этом же контуре означает ещё и длину
эмбарго — [nested_stage2.py:46](../research/walkforward/src/nested_stage2.py#L46),
[path_assembler.py:84](../research/walkforward/src/path_assembler.py#L84) и `:154`,
[runner.py:227](../research/walkforward/src/runner.py#L227). Это другая величина
(год торговых дней как ширина зазора), она не должна следовать за `ALPHA_ANNUAL_BARS`.
Слепая замена всех `252` сломает эмбарго.

## T-5. `_sharpe` возвращает 0.0 для вырожденного ряда. Важность: средняя

[research/walkforward/src/metrics.py:163](../research/walkforward/src/metrics.py#L163):

```python
return float(a.mean()/sd*math.sqrt(252)) if np.isfinite(sd) and sd > 1e-12 else 0.0
```

«Sharpe не определён» и «Sharpe равен нулю» — разные утверждения, здесь второе
подменяет первое. Это попадает в бутстрап:
[metrics.py:217](../research/walkforward/src/metrics.py#L217) и
[nested_contrast.py:122](../research/walkforward/src/nested_contrast.py#L122) считают
`boot[draw] = _sharpe(a[idx]) - _sharpe(b[idx])` по 5000 реплик. Вырожденная реплика
даёт не пропуск, а честный ноль, который входит в квантили `0.025/0.975` и в
`p_boot`. Доверительный интервал при этом смещается к нулю, а не расширяется.

## T-12. Пропущенный gross-возврат заполняется нулём

[research/walkforward/src/metrics.py:55](../research/walkforward/src/metrics.py#L55):

```python
gross = gross.reindex(net.index).fillna(0.0)
```

Третий случай молчаливой импутации после R-10 (`nan_to_num` в признаках) и T-5
(нулевой Sharpe). Пропуск в валовой доходности трактуется как «в этот день не
заработали ничего», после чего идёт в `(1+gross).prod()-1`. Отличить «не торговали»
от «нет данных» по результату уже нельзя.

## T-7. Блочный бутстрап вырождается на коротком ряде. Латентная

[research/walkforward/src/metrics.py:89-95](../research/walkforward/src/metrics.py#L89):

```python
starts = np.arange(max(1, n-block+1))
```

При `n < block` это `arange(1)`, то есть единственная стартовая позиция: все 5000
реплик идентичны, дисперсия нулевая, доверительный интервал схлопывается в точку, а
`p_boot` вырождается. Предупреждения нет.

Проверил оба места вызова — `len(a)` там равна длине ряда по всему окну разработки,
то есть сотням баров, так что сейчас случай не срабатывает. Опасность в том, что
защиты нет, а `block=63` передаётся позиционным литералом в обоих вызовах, поэтому
любой более короткий срез (отдельный фолд, короткая вселенная) даст бесшумно
нулевую ширину интервала.

## T-8. Геометрия параметризована, ветка WF зашита под N=6. Латентная

[path_assembler.py:79-88](../research/walkforward/src/path_assembler.py#L79) принимает
`n_groups` и `k_test_groups` аргументами и пробрасывает их из CLI (`--N`, `--k`), но
внутри ветка WF работает по литералам:

```python
wf_parts = [... for split_id in (0, 1)]
wf_expected = data.date_groups.loc[data.date_groups.group_id.isin([4, 5]), "date"]
```

Оба литерала верны только для N=6. Прогон чувствительности `n6k3` меняет `k`, а не
`N`, поэтому сейчас всё сходится. При `--N 8` проверка на
[:134](../research/walkforward/src/path_assembler.py#L134) поймает несоответствие и
упадёт — то есть тихо неверного результата не будет. Но сообщение скажет про
«duplicate/missing/extra dates», а не про то, что ветка WF не поддерживает эту
геометрию, и искать причину придётся долго.

## T-9, T-10, T-11. Мелкое в `runner.py`

**T-9.** Два смоук-флага связаны через два разных выражения:
[:121](../research/walkforward/src/runner.py#L121) `prefix = k_prefix or max_features or None`
задаёт число фичей, а [:146](../research/walkforward/src/runner.py#L146)
`if not max_train_dates and not max_features:` решает, включать ли гейты минимального
обучения. Комментарий на [:118-120](../research/walkforward/src/runner.py#L118)
предупреждает, что флаги «не должны путаться» — но при `--k-prefix 30 --max-features 100`
возьмётся 30 фичей и гейты будут выключены, чего не ждёт ни одно из двух прочтений.

**T-10.** [:142-143](../research/walkforward/src/runner.py#L142) `--max-train-dates`
обрезает обучение до последних N дат — смоук-ручка, живущая в боевом пути. Гейты она
заодно выключает (см. выше), так что прогон с ней внешне неотличим от полного.

**T-11.** Пороги литералами: `504` минимальных дат обучения и `max(50, 10*len(split_ids))`
минимальных строк ([:147-150](../research/walkforward/src/runner.py#L147)); в
`metrics.build_contrasts` оба практических порога зашиты прямо в словари строк —
`"practical_threshold": 0.005` для IC
([metrics.py:206](../research/walkforward/src/metrics.py#L206)) и `0.10` для Шарпа
([metrics.py:226](../research/walkforward/src/metrics.py#L226)) — при том что соседний
`nested_contrast.py` вторую из этих величин держит в именованной
[`SHARPE_THRESHOLD = 0.10`](../research/walkforward/src/nested_contrast.py#L46) и
подставляет её на [:130-131](../research/walkforward/src/nested_contrast.py#L130).

*Поправка: первая редакция сопоставляла `0.005` с `SHARPE_THRESHOLD`. Это разные
величины: `SHARPE_THRESHOLD` равен `0.10`, и его литерал-двойник — на `metrics.py:226`,
а не на `:206`. У порога `0.005` (по IC) именованного аналога нет вообще нигде.*

---

## Что проверил и не подтвердил

Две гипотезы этого круга не выдержали проверки; записываю, чтобы к ним не
возвращаться.

**Newey-West без ограничения лагов.** `metrics.py:34` берёт `lags = nw_lags_for(x)`
без клампа, а `phase2_lib.nw_se:198` ограничивает `min(lags, t-2)`. Выглядело как
расхождение: при `lags > t-2` срез `d[lag:]` пуст и SE обращается в NaN. Попытался
построить срабатывающий случай — не вышло: правило Эндрюса растёт как T^(1/3) и при
кэпе 30 не догоняет `t-2` ни на одной длине от 10 баров (проверено и на
околомаксимальной достижимой автокорреляции). Расхождения между копиями нет.

*Поправка к обоснованию: перебор был не нужен, гарантия сильнее и записана в самой
функции. [pool.py:127](../src/factor_research/pool.py#L127) возвращает
`max(0, min(max(base, andrews), 30, t - 2))` — кламп по `t-2` встроен в
`nw_lags_for`, поэтому она физически не может вернуть больше `t-2` ни при какой
автокорреляции. Значит копия в `phase2_lib.nw_se:198` не «защита от недостижимого
состояния», а дубль клампа, который вызываемая функция уже применила; в `metrics.py`
его нет по той же причине и правильно. Вывод прежний, основание — другое.*

**`--k-prefix` и `--max-features` считались неразличимыми.** На строке 121 они
действительно сливаются в одно выражение, но различие реализовано ниже, на строке
146: гейты выключает только `--max-features`. Комментарий не врёт, различие есть.
Осталась только их совместная комбинация (T-9).

---

## Что написано хорошо

- [scripts/exp34_run.py:110-125](../scripts/exp34_run.py#L110) — гейт паритета `run_p0`:
  прежде чем считать эксперимент, быстрая векторизованная реализация RankIC
  сверяется с эталонной на одном композите до `1e-12`, и отдельно измеряется сдвиг
  среднего у поисковой версии. Это образец того, как держать быструю копию, не теряя
  доверия к числам. Из двенадцати реализаций IC так проверена одна пара — стоит
  распространить приём на остальные.
- [research/walkforward/src/runner.py:107-112](../research/walkforward/src/runner.py#L107) —
  разрешение относительного пути к вложенным отчётам с проверкой, что он остался
  внутри контура, и комментарий, объясняющий, почему путь резолвится от корня
  контура, а не от cwd. Ошибку такого рода обычно чинят молча.
- [path_assembler.py:134-135](../research/walkforward/src/path_assembler.py#L134) —
  сборка WF-пути сверяется с ожидаемым календарём на точное равенство индекса, а не
  на длину.
- `predictive_metrics` и `_path_metrics` кладут в строку `coverage` и
  `degenerate_fraction` — метрики качества самих данных рядом с метриками качества
  модели.

---

## Что меняется в плане после третьего прохода

**Этап 0а дополняется** (правки, не меняющие ни одного числа при текущих настройках):
заменить литералы `252` в `metrics.py:60,61,163` на `ANNUAL_BARS` — **не трогая**
`252` в эмбарго (T-2).

**Новый этап 1а — свести соглашения о вырожденных днях, раньше всего остального.**
T-1 и T-5 меняют то, что уже напечатано в отчётах walk-forward, и чинятся дешевле
остальных находок: одна функция с явным аргументом вместо двух, и NaN вместо 0.0 у
неопределённого Sharpe. До этого шага таблицы «модель ↔ метрика» и «модель против
модели» в отчёте walk-forward сравнивать между собой нельзя.

**Этап 1 расширяется до T-4.** Десять реализаций дневного IC — не десять
мест для экономии строк, а десять независимых наборов решений о вырожденных
днях, минимальном числе имён, ранжировании таргета и обработке пропусков. Сводить их надо вместе с D-1 и
D-2, одним подходом, с гейтом паритета по образцу `run_p0` на каждую оставленную
быструю копию.

**Новый этап 1б — одна поправка на множественность (T-3).** Выбор между FDR и FWER
и способ счёта `m` должны стать явными аргументами и попадать в отчёт. Пока их
четыре штуки по контурам, «значимо» в двух отчётах означает разное.

Порядок целиком, с учётом всех трёх проходов:

```
0а  дешёвые правки, не меняющие чисел: V1_END/V2_START, границы окон, 252 → ANNUAL_BARS
0б  характеризационные тесты на копии equal_rank, IC, меток, бутстрапа
1а  вырожденные дни: одна функция + NaN вместо 0.0                       ← меняет отчёты WF
1б  одна поправка на множественность, семейство и m — аргументы          ← меняет выводы
1   equal_rank, дневной IC (12 копий), блочный бутстрап → factor_lab      ← меняет числа
2   _fit_predict и _fit_signs в factor_lab, развязать три контура
2б  развязать nested_stage2 и run_stage2                                 ← риск для боевого архива
3   sha256, метки, MIN_TRAIN_ROWS, пороги
3б  одна защита партиции по датам вместо имени файла
4   длинные функции, начиная с _fit_predict и build_report
5   мёртвый код, упаковка research/* в пакеты
```

---

# Четвёртый проход: решающие правила

Три предыдущих круга читали структуру, границы окон и статистику. Здесь — сами
решающие правила: чем задача «сколько фичей» отвечает на свой вопрос
(`split_val_v1v2.py`, `precheck_turnover.py`), чем отвечает задача про сиды
(`seed_overfit_analysis.py`), и как выносится вердикт exp33 (`exp33_report.py`).

**Главный результат круга неожиданный: из шести гипотез четыре рассыпались при
проверке.** Правила контуров `features_k` и `seed_stability` предрегистрированы, и
код им следует дословно — включая те места, которые при чтении одного кода выглядят
как небрежность. Это меняет картину всего обзора: дефекты сосредоточены в
walk-forward и в общем слое, а не в контурах, отвечающих на два из трёх вопросов.

## Сводка четвёртого прохода

| № | Находка | Важность |
|---|---|---|
| F-1 | Обоснования решений живут в плане, а в коде нет ни одной ссылки | **высокая** |
| F-2 | Корреляция при <60 общих дней считается нулевой и поднимает фактор в порядке | **высокая** |
| F-3 | Две таблицы с разным правилом дней (236 против 254) разделены только текстом | средняя |
| F-4 | Условие 5 — контроль, который случайный набор проходит с вероятностью ½ | методологическая |
| F-5 | По 20 независимым сидам не считается ни одного интервала | методологическая |

---

## F-1. Обоснования живут в плане, кода они не касаются. Важность: высокая

Четыре гипотезы этого круга я снял, найдя обоснование **в `PLAN.md`, а не в коде**:

| Что выглядело дефектом при чтении кода | Где оказалось обоснование |
|---|---|
| Порядок факторов строится обходом семейств по кругу, без единого комментария — [precheck_turnover.py:174-181](../research/features_k/scripts/precheck_turnover.py#L174) | [PLAN.md:43](../research/features_k/PLAN.md) «Итоговый вложенный порядок формируется round-robin по…» |
| Условие 5 считается только для `equal_rank`, но гейтит все десять моделей — [split_val_v1v2.py:135](../research/features_k/scripts/split_val_v1v2.py#L135) | PLAN.md:227-228 «Этот флаг общий для всех моделей на той же…» |
| Подтверждение на V2 — голый знак точечной оценки `v2d >= 0`, при том что NW SE посчитана на той же строке — [split_val_v1v2.py:189](../research/features_k/scripts/split_val_v1v2.py#L189) | PLAN.md:373-375 «Подтверждение считается состоявшимся, если на V2 paired разность… неотрицательна» — это дословно предрегистрированное правило |
| В контуре сидов нет ни одного интервала, `spearmanr(...).statistic` берётся, а `.pvalue` того же объекта выбрасывается | seed_stability/PLAN.md:43 «SE по дням не выдумывать» |

Плюс пятая, снятая внутри самого кода: перестановочный знаменатель
[exp33_report.py:31](../scripts/exp33_report.py#L31) `PRIMARY_SETS = 500  # 1 + 499` —
канонический `(n+1)`, а не `n`.

Вывод не в том, что я ошибался пять раз. Вывод в том, что **читатель кода
систематически принимает предрегистрированное решение за небрежность**, потому что в
коде нет обратной ссылки. Ни один из четырёх фрагментов не содержит указания на
раздел плана, который его предписывает. Цена: каждый обзор, каждый новый участник и
каждая будущая правка начинаются с реконструкции того, что уже решено и записано.

Особенно наглядно у `v2d >= 0`: рядом вычисляются и складываются в ту же строку
`v2_paired_nw_se` и `v2_diff_over_se`, которые в решении не участвуют. Читатель видит
метрику неопределённости, которую правило игнорирует, и делает единственный
доступный ему вывод — что её забыли применить. План же требует её именно сообщать, а
решение принимать по знаку.

**Куда:** это самая дешёвая правка всего обзора — строка вида
`# PLAN.md §3.5: подтверждение = знак paired разности; SE сообщается, но не решает`
в четырёх местах. Никакого поведения не меняет, а снимает целый класс ложных находок.

## F-2. Корреляция при коротком перекрытии считается нулевой. Важность: высокая

[research/features_k/scripts/precheck_turnover.py:158](../research/features_k/scripts/precheck_turnover.py#L158):

```python
corr = ic_frame[ids].corr(method="pearson", min_periods=60).fillna(0.0)
```

Пара факторов, у которых меньше 60 общих дней с данными, получает корреляцию **0**,
то есть объявляется независимой. Дальше `distance = 1 - |corr|` даёт таким парам
максимальное расстояние 1.0, и кластеризация с порогом 0.70 разводит их по разным
семействам.

А порядок строится обходом семейств по кругу: **первым делом берётся лучший
представитель каждого семейства**. Значит фактор с короткой историей, чья
корреляция ни с кем не определена, попадает в собственное одноместное семейство и
получает место в самом начале порядка — до вторых представителей больших семейств.

Иначе говоря: «мало данных» превращается в «максимальное разнообразие» и повышает
позицию. Порядок замораживается в манифесте с проверкой sha256 и без пересчёта
используется всей Фазой 2 — то есть этим смещением заражены и абляция top-K, и
контур сидов, который берёт ту же вселенную.

В отличие от четырёх находок F-1, этой в плане нет: ни `min_periods`, ни правило
заполнения корреляции не упомянуты ни в `PLAN.md`, ни в `KB/`. Это не
предрегистрированное решение, а умолчание, попавшее в результат.

Насколько это влияет на порядок, из кода не видно — нужно посчитать, сколько пар
попали под `min_periods` и сколько одноместных семейств образовалось. `precheck`
складывает `n_correlation_families` в манифест, так что материал для проверки есть.

**Куда:** пары с недостаточным перекрытием должны быть не «независимыми», а
исключёнными из кластеризации (или объединяться консервативно, а не разводиться).
Минимум — считать и печатать долю таких пар.

## F-3. Две таблицы с разным правилом дней. Важность: средняя

`research/seed_stability/PLAN.md:34` предупреждает:

> `v1v2_arms.csv` — «**Считается по другому правилу дней** (прогрев, 236 дней вместо
> 254). С `seed_arms.csv` в одной таблице не смешивать. Использовать только как
> справочную сверку, не как источник чисел.»

Два файла с одинаковыми по смыслу колонками (`v1_rank_ic`, `v2_rank_ic`) посчитаны на
разном числе дней — 236 против 254, разница 7 %. Защита от смешивания — абзац в
плане; кода, который бы это проверял, нет: ни `236`, ни `254` не встречаются ни в
одном скрипте обоих контуров.

Входной контроль `validate_inputs`
([seed_overfit_analysis.py:54-119](../research/seed_stability/scripts/seed_overfit_analysis.py#L54))
устроен образцово — пять проверок, включая сверку годовых средних для seed=0 против
подневных путей с допуском `1e-12`. Но правило дней он не сверяет, потому что
сверяет другую пару файлов. То есть дисциплина в контуре есть, а именно эта дыра ею
не закрыта.

**Куда:** число дней, по которому посчитана каждая таблица, должно лежать **в самой
таблице** (колонка или сопроводительный json), а входной контроль — сверять его при
любом соединении.

## F-4. Условие 5 — контроль, который случайный набор проходит с вероятностью ½

[split_val_v1v2.py:127](../research/features_k/scripts/split_val_v1v2.py#L127):

```python
cond5[(u, k)] = bool(np.isfinite(tv) and tv >= med)
```

где `med` — медиана RankIC тридцати случайных наборов того же размера. Порог
задокументирован (PLAN.md:227) и выбран сознательно, поэтому это не дефект кода. Но
как гейт он почти ничего не отсекает: под нулевой гипотезой «top-K не лучше
случайного» вероятность превысить медиану ≈ 0.5.

Показательно, что рядом уже считается всё нужное для строгого варианта:

```python
"v1_random_p05": float(np.percentile(vals, 5)),
"v1_random_p95": float(np.percentile(vals, 95)),
"v1_topk_percentile": float((np.asarray(vals) < tv).mean() * 100),
```

Три величины пишутся в `v1v2_random_control.csv` и не участвуют в решении. Заменить
`tv >= med` на `tv >= p95` — правка в один символ, но она меняет предрегистрированное
правило, поэтому требует поправки к плану, а не рефакторинга.

Стоит держать в голове ещё одно: случайные наборы берутся равномерно из вселенной, а
top-K — это префикс порядка, построенного **разнообразием вперёд** (F-2). Значит
условие 5 сравнивает «разнообразный набор» со «случайным», и часть измеренного
превосходства — эффект структуры, а не качества отбора.

## F-5. По 20 независимым сидам не считается ни одного интервала

`seed_stability/PLAN.md:43` предписывает: «(среднее, SD, min, медиана, max, доли). **SE
по дням не выдумывать.**» Запрет обоснован: дневные RankIC автокоррелированы, и SE по
дням был бы фикцией.

Но сиды — не дни. Их двадцать, они независимы по построению, и по ним считаются
парные разности:

```
seed_overfit_analysis.py:219   "p2_minus_p1_mean": float((p2 - p1).mean())
seed_overfit_analysis.py:222   "share_p2_ge_p1":   float((p2 >= p1).mean())
```

Для парной разности по 20 независимым сидам `sd/√20` — не выдумка, а обычная ошибка
среднего; для доли 0.60 по 20 наблюдениям биномиальный интервал примерно ±0.21. Сейчас
и то и другое сообщается голой точкой, и вопрос «сколько в результате сида, а не
сигнала» получает ответ без указания, насколько сам ответ устойчив.

Формально код плану не противоречит — запрет касался SE по дням. Но применён запрет
шире, чем написан.

Отмечу отдельно сильное место: разложение в T4
([seed_overfit_analysis.py:229-240](../research/seed_stability/scripts/seed_overfit_analysis.py#L229))
делит наблюдаемый разрыв V1→V2 на общий сдвиг режима (`gbar`, среднее по всем K) и
чистый оптимизм отбора (`gnet = g - gbar`). Это правильная декомпозиция: без неё
любой разрыв списали бы на переобучение отбора, хотя часть его — просто разница
между 2023 и 2024 годами.

---

## Что написано хорошо

- [scripts/exp33_report.py:125-160](../scripts/exp33_report.py#L125) `primary_verdict` —
  самое строгое решающее правило во всём разобранном коде: перестановочный p-value с
  корректным знаменателем `(1+n)`, обе односторонние величины, блочный бутстрап CI, и
  вердикт выносится **только при согласии обоих** критериев. В выдачу кладётся
  `p_step = 1/500`, чтобы читатель видел разрешающую способность теста. Здесь же —
  единственный случай, когда «преимущество не обнаружено» является полноценным
  третьим исходом, а не отрицанием.
- `validate_inputs` в контуре сидов — пять проверок входа до единого вычисления,
  включая побитовую сверку агрегатов с подневными путями.
- [research/features_k/PLAN.md:361-364](../research/features_k/PLAN.md) — план сам
  фиксирует, что SE занижены, потому что `K*` выбран argmax'ом по 11-12 точкам того
  же окна, и что подтверждение на V2 «не эквивалентно честному holdout» (`:384`).
  Ограничения записаны там, где их обычно замалчивают.

---

## Что меняется в плане после четвёртого прохода

**В этап 0а добавляется F-1** — четыре комментария со ссылками на разделы плана.
Это самая дешёвая правка всего обзора: ноль изменений поведения, а снимается целый
класс ложных находок при будущих обзорах. Практическое подтверждение — этот круг:
четыре из шести гипотез были ложными именно из-за отсутствия таких ссылок.

**Новый этап 3в — F-2 и F-3.** Обе про то, что умолчание попало в результат:
корреляция при коротком перекрытии и правило дней, живущее в прозе. Обе чинятся без
пересчёта, если ограничиться диагностикой (посчитать и напечатать долю пар под
`min_periods`, положить число дней в таблицу). Исправление самого поведения `corr`
меняет замороженный ранкинг, а значит требует поправки к предрегистрации.

**F-4 и F-5 в план рефакторинга не входят.** Это методологические замечания к
предрегистрированным правилам, и решать их через рефакторинг нельзя — нужна поправка
к плану или сознательное решение оставить как есть.

---

# Пятый проход: общий слой, селекторы, покрытие

Предыдущие круги читали контуры. Здесь — то, на чём они стоят: разделяемые
статистические примитивы `src/factor_research/exp_stats.py`, тела селекторов
разнообразия `exp34_selectors.py`, мелкие модули walk-forward, покрытие тестами и —
отдельным пунктом — мой собственный `src/factor_lab/arms.py`.

Две находки этого круга воспроизведены численно, обе латентные: сегодняшние числа
ими не затронуты, но защиты от них в коде нет.

## Сводка пятого прохода

| № | Находка | Важность |
|---|---|---|
| P-1 | Пропуск в ряде даёт минимально возможный p-value вместо отказа | **высокая, латентная** |
| P-3 | 29 модулей целевого набора без единого теста | **высокая** |
| P-2 | `greedy_decorr` зацикливается при NaN в корреляции | **высокая, латентная** |
| P-6 | Седьмая реализация портфельных метрик, расходится с walk-forward втроём | средняя |
| P-4 | `max_drawdown` с противоположными знаками в двух контурах | средняя |
| P-5 | Величина под именем `Sortino` — не коэффициент Сортино | средняя |
| P-9 | Докстринг моего `arms.py` неверен для xgboost | средняя |
| P-7 | WF без эмбарго сравнивается с CPCV с эмбарго 252 | низкая |
| P-8 | Хвосты моего переименования: 3 безопасных, 11 трогать нельзя | низкая |

---

## P-1. Пропуск в ряде даёт минимально возможный p-value. Важность: высокая, латентная

[src/factor_research/exp_stats.py:105-125](../src/factor_research/exp_stats.py#L105) —
две функции, обе принимают массив без проверок, и на пропуске ведут себя
**по-разному**:

```
block_bootstrap_mean   → mean и обе границы CI становятся NaN
block_bootstrap_null_p → возвращает 1/(B+1), то есть МИНИМАЛЬНЫЙ достижимый p-value
```

Воспроизведение на ряде из 200 баров, блок 20, 500 реплик:

```
чистый     mean=+0.001153  CI=[+0.000067,+0.002479]  p=0.071856
один NaN   mean=+nan       CI=[+nan,+nan]            p=0.001996
```

Механизм: `observed = float(v.mean())` при пропуске равен NaN, сравнение
`np.abs(means) >= abs(observed)` даёт False на всех репликах, числитель остаётся
`1 + 0`, и p вырождается в `1/(B+1)`. Один пропущенный бар превращает «не значимо»
(p=0.072) в «максимально значимо» (p=0.002).

Опасно именно расхождение режимов: в `_contrast`
([exp33_report.py:171-174](../scripts/exp33_report.py#L171)) обе функции зовутся на
одном ряде, поэтому строка контраста получит NaN в `delta` и `ci95_low` — и конечный
крошечный `p`. Дальше по этому `p` работает BH-FDR
([exp33_report.py:217](../scripts/exp33_report.py#L217)), который отвергнет гипотезу с
неопределённым интервалом.

**Сегодня это не срабатывает, и не случайно.** exp33 закрывает дыру на входе:

- [exp33_report.py:81-86](../scripts/exp33_report.py#L81) `_atom_series` падает с
  `SystemExit` при **любом** количестве NaN, кроме «все», и сообщение прямо
  объясняет причину: «это не вырождение скора, а бары с <6 именами; см.
  reliability.json»;
- [exp33_run.py:717-723](../scripts/exp33_run.py#L717) заранее меряет
  `val_bars_below_6_names` и `val_min_names_per_bar` и кладёт их в `reliability.json`.

Проверил опубликованный ряд: `z2_primary/rankic_daily.csv` — 700 колонок × 508 баров,
**0 пропусков**. Числа exp33 этим дефектом не затронуты.

Проблема в том, что защита лежит в вызывающем, а не в функции. **`exp34` её не
повторяет:** [exp34_run.py:314-320](../scripts/exp34_run.py#L314) зовёт
`block_index_matrix` и `block_bootstrap_mean` без единой проверки на пропуски. Там
это выродится мягче — `ci95_low > 0` при NaN даёт False, и вердикт уйдёт в
«преимущество не обнаружено», — но уйдёт молча, и отличить «эффекта нет» от
«в данных дыра» по отчёту будет нельзя.

**Куда:** предусловие должно быть в самой функции — либо `dropna` с записью числа
выброшенных баров в результат, либо явное падение. Молчаливый NaN и молчаливый
минимальный p недопустимы оба, а вместе — особенно.

## P-2. `greedy_decorr` зацикливается при NaN в корреляции. Важность: высокая, латентная

[scripts/exp34_selectors.py:91-111](../scripts/exp34_selectors.py#L91). Кандидат
допускается условием `worst[pos[f]] < theta`; если допустимых нет, `theta`
поднимается на шаг и цикл повторяется. Для NaN сравнение `nan < theta` даёт **False
при любом theta**, поэтому такой фактор недостижим навсегда, а внешний цикл
`while len(chosen) < k_max` не завершается.

Воспроизведение на матрице 5×5 с одной неопределённой строкой: выбрано 4 из 5 за
100000 шагов, `theta` доросла до 5000.5, список `escalations` рос всё это время без
ограничения.

Откуда там мог бы взяться NaN: [exp34_selectors.py:62-64](../scripts/exp34_selectors.py#L62)
строит матрицу как `np.corrcoef` по развёрнутым в вектор z-score. `np.corrcoef`
считает по всему вектору целиком, поэтому **одна пустая клетка у фактора делает NaN
всю его строку и весь его столбец**.

Проверил кэш `experiments/exp34_diversity_selection/corr_fit.npz`: 347×347,
**0 NaN**. Сегодня не срабатывает — вайды на FIT плотные, что exp33 отдельно
проверяет. Но ни ассерта на конечность матрицы, ни потолка на `theta`, ни предела
на число эскалаций в коде нет: между рабочим состоянием и зависанием стоит только
свойство данных.

**Куда:** ассерт `np.isfinite(corr).all()` в `corr_fit` (одна строка, ловит проблему
там, где её видно) и потолок `theta <= 1.0` в цикле — при |corr| ≤ 1 любое theta > 1
допускает всех, так что превышение единицы уже означает ошибку, а не нехватку
порога.

## P-3. 29 модулей целевого набора без единого теста. Важность: высокая

Скилл ставит наличие тестов обязательным условием рефакторинга. Замер:

```
покрыто тестами:      cpcv_splitter, data_adapter, leakage_audit,
                      model_adapters, path_assembler   (5 из 13 модулей walk-forward)
                      exp33_run, exp33_feature_sets    (через tests/test_exp33.py)

без тестов (29):
  features_k (все 12):  phase2_lib, run_topk_ablation, precheck_turnover,
                        split_val_v1v2, summarize_topk, build_feature_sets,
                        exp_block_bootstrap, exp_factor_turnover,
                        exp_model_comparison, exp_pnl_diagnostics,
                        exp_seed_stability, recalc_elasticnet_one_feature
  seed_stability (все 3): run_seed_paths, seed_overfit_analysis,
                        merge_seed_path_shards
  walkforward (8):      runner, metrics, nested_contrast, nested_stage2,
                        final_manifest, portfolio_adapter, watch_runs, wf_baseline
  exp34/exp35 (6):      exp34_run, exp34_selectors, exp34_report,
                        exp35_arms, exp35_holdout_k, exp35_fig
```

*Поправка: первая редакция называла 28 модулей и «5 из 12» по walk-forward, потеряв
`runner.py`. Модулей в `research/walkforward/src` тринадцать, не двенадцать; `runner.py`
не упоминается ни в одном тесте контура, так что непокрытых там восемь, а всего 29.
Пропуск неудачный: `runner.py` — это ровно то место, где живут T-9, T-10 и T-11, и
где `--max-train-dates` умеет молча выключить оба гейта минимального обучения.*

Контуры, отвечающие на **две задачи из трёх** — «сколько фичей» и «влияние сидов», —
не покрыты ни одним тестом целиком. Не покрыты `metrics.py` с `nested_contrast.py`,
где живут находки T-1, T-3, T-5 из третьего прохода, `nested_stage2.py` с подменой
глобалей (R-6) и `runner.py` с находками T-9, T-10, T-11.

Наблюдение, которое стоит отдельного внимания: **единственный тщательно покрытый
модуль — `cpcv_splitter.py` — оказался и единственным, в котором за пять кругов не
нашлось ни одного дефекта.** Это не доказательство, но совпадение говорящее.

**Куда:** это и есть этап 0б. Начинать не с покрытия вообще, а с характеризационных
тестов ровно на те функции, которые этапы 1-1б будут двигать.

## P-4, P-5, P-6. Портфельные метрики: седьмая реализация

`exp_stats.perf_metrics` и `metrics.portfolio_metrics` считают пересекающийся набор
величин и расходятся в трёх местах.

**P-4. Знак просадки противоположный.** Проверено численно на одном ряде:

```
exp_stats.max_drawdown   = +0.497476     (mdd = -dd.min())
walkforward.max_drawdown = -0.497476     (mdd = dd.min())
```

Итоговый Calmar в обоих совпадает (walk-forward берёт `abs(mdd)`), но само поле
`max_drawdown` в двух выгрузках имеет разный знак. Любое соединение таблиц или
общий график перевернёт половину значений без единой ошибки.

**P-5. Величина под именем `Sortino` — не коэффициент Сортино.**
[exp_stats.py:55](../src/factor_research/exp_stats.py#L55):

```python
sortino = r.mean() / downside.std(ddof=1) * np.sqrt(ANN)   # downside = r[r < 0]
```

Стандартное downside deviation — корень из среднего квадрата отклонений **вниз от
цели, по всем наблюдениям**: `sqrt(mean(min(r, 0)**2))`. Здесь вместо этого взята
выборочная σ подмножества отрицательных дней: другое центрирование (среднее
отрицательных вместо нуля) и другой знаменатель (`n_neg - 1` вместо `N`). Величина
систематически иная, и в какую сторону — зависит от формы хвоста.

Функция перенесена из ноутбука дословно и заморожена ради репликации
([докстринг модуля](../src/factor_research/exp_stats.py#L3): «переписывать нельзя»),
поэтому чинить формулу нельзя. Но имя ключа `'Sortino'` в выдаче обещает
общепринятую величину, которой там нет.

**P-6. Расхождение аннуализации — в пользу exp_stats.** Здесь показательное
сравнение с находкой T-2: `exp_stats` берёт `ANN = ANNUAL_BARS` из канона и явно
это комментирует — [«В ноутбуке это литерал 252; здесь та же величина из
единственного источника контура»](../src/factor_research/exp_stats.py#L21), — а
`research/walkforward/src/metrics.py` в трёх местах оставляет литерал. То есть в
одном репозитории есть и правильный образец, и его нарушение, причём образец старше.

Третье расхождение: `metrics.portfolio_metrics` защищает возведение в степень
проверкой `equity.iloc[-1] > 0`, `exp_stats.perf_metrics` — нет; при полной потере
капитала `eq.iloc[-1] ** (1/years)` даст NaN или комплексное значение.

## P-7. WF без эмбарго сравнивается с CPCV с эмбарго 252

[wf_baseline.py:28-29](../research/walkforward/src/wf_baseline.py#L28) создаёт
`SplitDefinition` с пустым набором эмбарго и `embargo_bars=0`, тогда как CPCV-геометрия
работает с `embargo_bars=252`. При этом [metrics.py:281-293](../research/walkforward/src/metrics.py#L281)
кладёт число WF в распределение чисел CPCV и считает перцентиль.

Это задокументировано: `PREREGISTRATION.md:76` — «Train строго раньше test;
применяется boundary label purge, **post-test embargo отсутствует**». То есть снова
случай F-1: решение предрегистрировано, а в коде стоит голый `0` без ссылки.

Замечу как вопрос к методологии, а не как дефект кода: перцентиль считается между
геометриями с разной защитой от утечки, и в выдаче `wf_percentile` этой асимметрии
нет. Стоит убедиться, что так и задумано.

## P-8. Хвосты моего переименования

Мой `sed` 2026-08-31 заменял `ChatGPT` с заглавной; строчные вхождения уцелели.
Их 14, и они делятся на две группы с противоположным обращением:

**Безопасно переименовать (3, все в коде):**
```
research/walkforward/src/leakage_audit.py:17,25   атрибут-флаг _chatgpt_wf_guard
research/walkforward/src/data_adapter.py:83       имя динамического модуля chatgpt_wf_factor_{id}
```

**Трогать нельзя (11):** строки `"schema": "chatgpt-wf-*-v1"` в
`research/walkforward/manifests/*.json` и в `final_manifest.py:114`, который их
выписывает. Это идентификаторы схемы в замороженных манифестах, чьи sha256 закреплены
в `manifests/experiment.json`. Переименование схемы изменит хеши и обесценит
предрегистрацию — ровно та ошибка, от которой я предостерегал в А-2 про `252`.

## P-9. Самопроверка: докстринг моего `arms.py` неверен для xgboost

В [src/factor_lab/arms.py](../src/factor_lab/arms.py) я написал, что `Combiner`
берёт сид из своего аргумента и затирает переданный в `params`. Проверил численно:

```
xgboost    params.seed=777, Combiner(seed=0) → эффективный сид модели: 777
lightgbm   params.seed=777, Combiner(seed=0) → эффективный сид модели: 0
catboost   params.seed=777, Combiner(seed=0) → эффективный сид модели: 0
```

`Combiner` затирает сид у lightgbm (через `_lgb_determinism`) и у catboost (явным
`random_seed=self.seed`), но у xgboost — **нет**: его `_fit_xgboost` не кладёт
`random_state` в базовый словарь, и значение приходит из `params`. То есть
`params_for_combiner(name, seed=...)` действует ровно на один арм из десяти, а мой
докстринг утверждает, что ни на один.

Поведение это сегодня не меняет: `MODEL_SEED = 0`, и реестр отдаёт `random_state=0`,
как и прежний `arms.json`. Но при переборе сидов через `Combiner(seed=s)` девять
армов сдвинутся, а xgboost молча останется на нуле.

Исправить надо две вещи, и вторая важнее моей: докстринг в `arms.py` — и сам
`Combiner`, где два из трёх древесных бэкендов берут сид из `self.seed`, а третий из
`params`.

---

## Что написано хорошо

- [exp33_report.py:81-86](../scripts/exp33_report.py#L81) вместе с
  [exp33_run.py:717-723](../scripts/exp33_run.py#L717) — тот случай, когда автор
  предвидел ровно ту дыру, которую я нашёл в P-1, закрыл её проверкой на входе и
  положил рядом диагностику, объясняющую причину. Сообщение об ошибке называет не
  симптом, а механизм: «бары с <6 именами; см. reliability.json».
- [leakage_audit.py:17-25](../research/walkforward/src/leakage_audit.py#L17) —
  идемпотентная установка охранника через флаг на объекте функции. В `phase2_lib`
  тот же приём написан без флага и оборачивает `pd.read_parquet` заново при каждом
  вызове.
- [exp34_selectors.py:132-156](../scripts/exp34_selectors.py#L132) `cluster_rep`
  возвращает не только набор, но и фактическое число кластеров, когда их вышло
  меньше запрошенного — недобор записывается, а не маскируется добором «лучших из
  оставшихся».
- [wf_baseline.py:26-27](../research/walkforward/src/wf_baseline.py#L26) — прямой ассерт
  «train строго раньше test» вместо надежды на то, что геометрия задана верно.
- `exp_stats.block_bootstrap_null_p` — канонический знаменатель `(B+1)` и правильное
  центрирование ряда на наблюдённом среднем. Дефект P-1 не в статистике, а в
  отсутствии предусловия.

---

## Что меняется в плане после пятого прохода

**Этап 0б (тесты) повышается до блокера и получает точный список.** Начинать не с
покрытия вообще, а с характеризационных тестов на то, что двигают этапы 1-1б:
четыре копии `equal_rank`, двенадцать реализаций дневного IC, три бутстрапа, две
версии обработки вырожденных дней. Дополнительно — два теста на воспроизведённые
здесь латентные отказы (P-1 и P-2): они пишутся за десять минут и фиксируют
поведение до того, как кто-то на него наступит.

**Новый этап 0в — предусловия в общем слое, до любого переноса.** Три однострочных
правки, каждая ловит отказ там, где он виден:

```
exp_stats.block_bootstrap_mean / _null_p   явная проверка на пропуски
exp34_selectors.corr_fit                   assert np.isfinite(corr).all()
exp34_selectors.greedy_decorr              потолок theta <= 1.0
```

**В этап 1 добавляется P-6** — портфельные метрики становятся седьмой семьёй копий
рядом с `equal_rank`, дневным IC и бутстрапом. Знак `max_drawdown` (P-4) чинится там
же; `Sortino` (P-5) — переименованием ключа, не формулы.

**P-9 — правка в моём собственном коде, вне очереди:** докстринг `arms.py` сейчас
вводит в заблуждение, и это моя недоработка, а не наследство. Выравнивание сида в
`Combiner` — отдельная задача, она меняет поведение и требует решения.

---

# Приложение: протокол независимой сверки (2026-08-31)

Документ перепроверен по исходникам вторым заходом: около полусотни утверждений
сличены с кодом, два численных результата воспроизведены заново, номера строк
восстановлены по `grep -n` и AST, а не по памяти.

## Что исправлено

| Где | Что было неверно |
|---|---|
| D-2 | «Ни один из трёх контуров не зовёт `ic_series`» — зовут, дважды в `features_k` и раз в exp33 |
| D-2 | Три копии названы одной величиной; на деле две из трёх не ранжируют таргет и считают не Spearman |
| R-4 | Панель холдаута названа примером того, что охранник пропустит; `test.parquet` там как раз есть, дыра в соседних `train/val.parquet` |
| D-5 | `block=20` приписан умолчанию `exp_stats.py:65`; настоящий источник — `exp33_feature_sets.py:128` |
| D-5 | Рецепт «обязательный аргумент без умолчания» уже исполнен в `block_index_matrix` |
| T-4 | «Двенадцать реализаций» — две позиции оказались обёртками над каноном, реализаций десять |
| T-11 | `0.005` сопоставлен с `SHARPE_THRESHOLD = 0.10`; двойник этой константы — на `metrics.py:226` |
| P-3 | Потерян `runner.py`: модулей walk-forward 13, непокрытых 8, всего 29, а не 28 |
| I-2 | Импортёров `_xs_zscore` пять, а не два; два неназванных — внутри охвата |
| R-10 | `nan_to_num` подан как особенность walk-forward; `features_k` делает то же |
| NW-лаги | Вывод верен, но основание другое: `t-2` вшит в саму `nw_lags_for` (`pool.py:127`) |
| Строки | ±1…3 в T-12, R-8, R-9, R-11, R-12, R-13, P-5, F-1, F-4, F-5, D-1; в `wf_baseline` две ссылки были переставлены |
| D-4 | «Все пять считают хеш файла» — `sha256_text` хеширует строку |
| L-таблица | У `_fit_predict` девять `if model ==`, а не восемь |

## Что подтвердилось

Охват 9237 строк (5783 + 3454 — пересчитано). Вся таблица длин функций и глубин
вложенности — все шестнадцать строк совпали с замером по AST, включая обе `depth=6`
и четыре `depth=5`. Все пять реализаций `sha256` по своим адресам; четыре пролога
D-6; три блока `except Exception` из вводного абзаца.

**P-1 воспроизведён:** ряд из 200 баров, блок 20, 500 реплик — чистый ряд даёт
`p = 0.307`, один подставленный NaN даёт `mean = nan`, `CI = [nan, nan]` и
`p = 0.001996`, то есть ровно `1/(B+1)`. Механизм подтверждён.

**P-2 подтверждён чтением:** `worst[pos[f]] < theta` при NaN ложно при любом theta,
`np.maximum` разносит NaN по всему `worst`, внешний `while` не завершается. Кэш
`corr_fit.npz` — 347×347, 0 NaN, как и заявлено. `rankic_daily.csv` — 508 баров,
700 колонок, 0 пропусков.

**P-9 подтверждён:** `_fit_xgboost` не кладёт `random_state` в базовый словарь, а
`params.update({k: v for k, v in self.params.items() if k not in params})`
пропускает его из `params`; `params_for_combiner` через `params()` этот ключ
подставляет (`arms.py:157-160`), так что докстринг `arms.py:169-170` противоречит
собственному коду.

R-6 сверен построчно, включая оба места глобального поиска в `run_stage2` (`:89`,
`:619`, `:353`). Ловушка T-2 подтверждена: `252` как эмбарго в четырёх местах
(`nested_stage2.py:46`, `path_assembler.py:84` и `:154`, `runner.py:227`).
T-8, T-9, T-10, T-11 — построчно. F-1: все четыре цитаты из `PLAN.md` стоят на
указанных строках дословно. F-3: `236` и `254` действительно не встречаются ни в
одном скрипте обоих контуров. P-8: ровно 14 строчных вхождений, разбивка 3 / 11
верна. X-1: все три функции действительно не вызываются. «24 теста» в
`research/walkforward/tests` — верно: 17 `def test_` разворачиваются
параметризацией в 24 кейса, прогон зелёный.
