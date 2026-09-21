# Изолированное окружение исследования

Назначение: собрать `clasters_research/.runtime/venv` — отдельный интерпретатор со своим
набором пакетов, чтобы прогон не зависел от состояния корневого `.venv` и чтобы версии
попадали в манифест прогона (§5.9).

**Все команды ниже выполняет пользователь.** Агент подготовил файлы зависимостей и текст,
но ничего не устанавливал и не запускал: AGENT_PLAN §2.11 и §2.12.

Файлы, на которые опирается инструкция:

| Файл | Что в нём |
|---|---|
| `clasters_research/requirements.in` | прямые зависимости с объяснением, зачем каждая |
| `clasters_research/requirements.lock.txt` | полный список с точными версиями — ставить нужно именно его |
| `clasters_research/requirements-optional.txt` | `hdbscan` и `scikit-learn-extra`; Q2 и Q3 закрыты против обоих — не ставить |
| `clasters_research/env.sh` | подхватывает venv, если он создан, и печатает подсказку, если нет |

---

## 0. Что должно быть до установки

- Python **3.12.5**. Эта же версия стоит за корневым `.venv`
  (`/Users/pavelfo/.pyenv/versions/3.12.5`). Другой патч-версией окружение соберётся,
  но это факт для журнала решений, а не мелочь.
- **Q10 закрыт 2026-09-03:** пользователь установил `requirements.lock.txt`, снятый с
  корневого `.venv` (numpy 2.5.1, scipy 1.18.0, scikit-learn 1.9.0), и получил полный
  PASS S2 preflight. Этот набор теперь является зафиксированным численным стеком; менять
  пины без новой записи решения и повторного preflight нельзя.
- `uv` (вариант A) либо системный `python3.12` (вариант B).
- Свободного места примерно 700 МБ: numpy, scipy, scikit-learn, pyarrow и matplotlib
  вместе весят немало.

Каталог `.runtime/` уже перечислен в `clasters_research/.gitignore`, поэтому venv в git
не попадёт.

---

## 1. Установка, вариант A — `uv` (рекомендуется)

Корневой `.venv` собран через `uv`, поэтому этот путь ближе всего к тому, откуда взяты
версии lock-файла. Это не доказательство совпадения с историческим окружением exp33:
его версии в артефактах не записаны, поэтому соответствие проверяется preflight-гейтом.

```bash
cd /Users/pavelfo/Documents/Projects/evolve_alpha
uv venv --python 3.12.5 clasters_research/.runtime/venv
```

```bash
uv pip install --python clasters_research/.runtime/venv/bin/python \
  -r clasters_research/requirements.lock.txt
```

## 1'. Установка, вариант B — штатный `venv` + `pip`

Если `uv` недоступен.

```bash
cd /Users/pavelfo/Documents/Projects/evolve_alpha
python3.12 -m venv clasters_research/.runtime/venv
```

```bash
clasters_research/.runtime/venv/bin/python -m pip install --upgrade pip
```

```bash
clasters_research/.runtime/venv/bin/python -m pip install -r clasters_research/requirements.lock.txt
```

---

## 2. Проверка

Версия интерпретатора:

```bash
clasters_research/.runtime/venv/bin/python -V
```

Ожидается `Python 3.12.5`.

Версии пакетов — должны совпасть с `requirements.lock.txt` строка в строку:

```bash
clasters_research/.runtime/venv/bin/python -c "import importlib.metadata as m; [print(f'{p}=={m.version(p)}') for p in ('numpy','pandas','scipy','scikit-learn','pyarrow','matplotlib','jsonschema','threadpoolctl','pytest')]"
```

Изоляция от корневого `.venv` и от системных пакетов:

```bash
clasters_research/.runtime/venv/bin/python -c "import sys, numpy; print(sys.prefix); print(numpy.__file__)"
```

Оба пути обязаны начинаться с `.../clasters_research/.runtime/venv`. Если `numpy`
подтянулся из корневого `.venv` или из системы — изоляции нет, и это надо чинить до
расчётов.

Окружение целиком:

```bash
source clasters_research/env.sh
```

В последней строке должно быть `venv=.runtime/venv`. Если печатается
`venv НЕ создан` — интерпретатор не найден по пути `.runtime/venv/bin/python`.

Контракт и тесты (это уже команды из handoff S1, а не часть установки):

```bash
python clasters_research/run.py list
```

```bash
python -m pytest clasters_research/tests -q
```

---

## 3. Чего в этом окружении делать нельзя

- **Не ставить репозиторий пакетом** (`pip install -e .`, `uv sync` в корне): это
  создаёт `*.egg-info` и правит файлы вне `clasters_research/`, что запрещено §2.3.
  Импорты работают через `PYTHONPATH`, который выставляет `env.sh`:
  `src` репозитория плюс `clasters_research/src`.
- **Не ставить `hdbscan` и `scikit-learn-extra`.** Q2 и Q3 закрыты пользователем
  2026-09-04 против обоих пакетов: K-Medoids — локальная реализация, HDBSCAN — версия из
  `sklearn.cluster` с `persistence_mean = NA` по причине `dependency_missing`. Они лежат
  в `requirements-optional.txt` отдельно именно поэтому; установка изменила бы уже
  принятое решение и потребовала бы новой записи в журнале §11.
- **Не обновлять пины** «заодно». Смена версии `numpy`, `scipy` или `scikit-learn`
  меняет числа и требует повторного структурного контроля §5.6.
- `gigaevo`, `hydra`, `redis`, `lightgbm`, `optuna`, `statsmodels` этому исследованию не
  нужны: цепочка импортов `foundation.*` → `factor_portfolio.*` →
  `factor_research.ic_metrics` тянет только `numpy` и `pandas`.

---

## 4. Откат и пересборка

Venv — расходный материал, в git его нет:

```bash
rm -rf clasters_research/.runtime/venv
```

После этого `source clasters_research/env.sh` снова напечатает `venv НЕ создан`, а
установку можно повторить с шага 1. Остальное содержимое `.runtime/` (кэши matplotlib,
joblib, xdg) удаляется так же безопасно.
