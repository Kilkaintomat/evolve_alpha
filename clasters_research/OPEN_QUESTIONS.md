# Открытые вопросы

В выбранном пользователем контуре `prepare-ari-data` +
`average/spectral/kmeans/gmm` открытых вопросов перед S6 нет. Две исключённые из
реальных запусков ветки намеренно остаются открытыми и перечислены в
`config.open_questions`: Q16 блокирует discovery, Q17 блокирует kmedoids.

Этот файл сохраняется как точка входа: если появится новый нерешённый вопрос, он записывается
сюда и одновременно в `config.open_questions`, иначе контрактные тесты его не увидят.

## Где искать закрытые вопросы

| Вопрос | Решение | Где зафиксировано |
|---|---|---|
| Q1, Q1-final | K = 263 | `config.decisions`, `axes.k_identity` |
| Q2 | K-Medoids — локальная реализация, интерфейс разбиений | `config.methods.kmedoids`, `methods.shared.partition_interface` |
| Q3 | `sklearn.cluster.HDBSCAN`, `persistence_mean = NA` с причиной `dependency_missing` | `config.discovery.hdbscan` |
| Q4 | Локальный read-only адаптер сделок, гейты `1e-12` / `1e-9` | `config.book.trade_definition` |
| Q5 | Относительный допуск структурного контроля `1e-6` | `config.tolerances.struct_control_rel_tol` |
| Q6, Q6-partial | Все оставшиеся численные значения приняты как есть | `config.tolerances`, `config.formats` |
| Q7 | Дизайн B: кластеризуется только strong = 263 | `config.controls.design` |
| Q8, Q8-partial | Две линии benchmark; эталон PNL base — `0.8127966302220127` | `config.reference_controls.equal_rank_full_k347` |
| Q9 | Вложенный benchmark strong в этом исследовании не считается | `config.decisions` |
| Q10 | Пины изолированного окружения | `config.environment`, `requirements.lock.txt` |
| Q11 | Потолки WARN: corr `1e-12`, row norm `1e-8`, negative mass `1e-10` | `config.checks` |
| Q12 | Первый медоид — `int(rng.integers(n))` | `config.methods.kmedoids.params.first_medoid` |
| Q13 | Три исправления контракта перед S4 | `config.methods`, `config.checks.exact_k`, `checks.gmm_degeneracy` |
| Q14 | Пакет перед S5: контракт `k_abs`, владелец `equal_rank_parity`, edge cases трёх методов | `config.methods.shared.input_contracts.k_abs`, `checks.equal_rank_parity.owner`, `config.discovery.shared` |
| Q15 | Ограниченный основной контур и контракт S6 | `config.execution_scope`, `metrics.level1`, `bootstrap.ari_data`, `checks` |

## Текущие открытые вопросы

| Вопрос | Заблокированная ветка | Решение по умолчанию, которое нельзя применять молча |
|---|---|---|
| Q16 | HDBSCAN/AP discovery | ARI на пересечении clustered subset с `n_compared`; артефакты под `runs/<run_id>/<algorithm>/` с `discovery_id` |
| Q17 | K-Medoids | `rng.choice(n, p=weights/sum(weights))` для медоидов 2..K и отдельный convergence WARN |

Пока пользователь отдельно не закроет вопрос, соответствующую ветку запускать нельзя.

## Контракт входа закрыт полностью

Пробел `k_abs` закрыт в S4.5: `methods.shared.input_contracts.k_abs` — это объект с
границами (`float64`, квадратность, конечность, `min >= 0`, `max <= 1 + 1e-12`, симметрия
`1e-12`, диагональ `1` в допуске `1e-12`), сортировкой обеих осей и явным запретом ремонта
входа. Реализация — `clasters.partitions.check_similarity_matrix` и
`check_similarity_inputs`; пользуются им `spectral` и `affinity_propagation`. PSD повторно
не проверяется: его гейтит S2 через `checks.embedding_negative_mass`. Трёх типов входа
теперь три валидатора, и незаданных среди них не осталось.

## Одно отступление от буквы Q14, записанное в контракт

Q14 требовал, чтобы у единственного прогона с `objective_direction = "none"` поле
`objective` было пустым. У `average` в нём лежит его же зарегистрированный
`native_objective` — `last_included_merge_height` (§3.4 п.4), и обнуление изменило бы уже
замороженный формат `partition_runs.csv`. Поэтому проверяется единственность прогона, а
неучастие `objective` в выборе обеспечено тем, что селектор его при `none` не читает.
Записано в `methods.shared.canonical_selection_none.deviation_from_q14_note` и в решении
Q14.

## Сериализационные конвенции S3

Чисто технические, на числа не влияют и решения не требуют: список `medoid_fids` пишется
через `|`, строки обоих артефактов сортируются по `(k, seed)`, `labels_sha256` считается по
отсортированному по `fid` компактному JSON-списку пар `[fid, cluster_id]`.
