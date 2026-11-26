# Локальная LLM: от архива эволюции до PDF и JSON

Квант открывает репозиторий `alpha-factory` (NABLA) в агенте на рабочем компьютере. Движок эволюции работает на сервере. Подготовка отчёта и рисунков выполняется Python-скриптами. Локальная LLM выбирает архив и нужную редакцию, вызывает CLI, сверяет результаты и даёт кванту ссылки на файлы. Доступ к модели для самой отрисовки не требуется.

## 1. Рабочие копии

На рабочем компьютере и на сервере установите одну версию харнеса. Примеры используют Bash, Python 3.12 и SSH-профиль `alpha-server`. На Windows команды можно выполнять в WSL. Для новой копии на каждой машине выполните

```bash
mkdir -p "$HOME/research"
cd "$HOME/research"
git clone --branch feature/evo-report-plot https://github.com/feD0s/alpha-factory.git
cd alpha-factory
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-demo.lock.txt
.venv/bin/python scripts/af.py verify
.venv/bin/python scripts/af.py list
.venv/bin/python scripts/af.py evo-report --help
.venv/bin/python scripts/af.py evo-plot --help
git rev-parse HEAD
```

В существующей чистой копии используйте `git pull --ff-only` в нужной ветке. Для повторяемой сборки сравните результат `git rev-parse HEAD` на обеих машинах и запишите SHA харнеса рядом с пакетом. Для автономного сервера пакеты из lock-файла можно установить из внутреннего зеркала или каталога колёс. Откройте каталог харнеса в локальном агенте. Точки входа описаны в [evo-report](../.agents/skills/evo-report/SKILL.md) и [evo-plot](../.agents/skills/evo-plot/SKILL.md).

Для отчётов достаточно зависимостей выше. Для рабочего места с коннекторами NABLA установите также `requirements-data.lock.txt` и `./integrations/market-data/sdk` по [инструкции рабочего места](getting-started.md). Проверить весь локальный путь без сервера и доступа к модели можно на встроенном синтетическом примере SBER. Из корня NABLA выполните

```bash
JOB=$(mktemp -d)
.venv/bin/python experiments/demo/prepare_sber_bars.py --output "$JOB/bars.parquet"
.venv/bin/python scripts/af.py target-shares generate --bars "$JOB/bars.parquet" --output "$JOB/signals"
.venv/bin/python scripts/af.py target-shares evaluate --bars "$JOB/bars.parquet" --bundle "$JOB/signals" --output "$JOB/run"
.venv/bin/python scripts/af.py evo-report --input "$JOB/run" --format both --human-detail both --out "$JOB/report"
```

На выходе доступны результаты сделок в `$JOB/run`, PDF и JSON в `$JOB/report`. Для удалённой эволюции агент запускает штатный CLI движка через SSH, затем возвращает результаты в NABLA по шагам 3–4. Автоматическая отправка произвольного пула из клиента через серверный MCP пока описана как проект интеграции. [Контракт передачи и сверки оценщика](../integrations/gigaevo/README.md).

## 2. Подготовить или выбрать запуск на сервере

Для готового архива перейдите к шагу 3. Для новой эволюции задайте параметры собственного OpenAI-совместимого сервиса в серверной сессии: `EVO_BASE_URL` — корень API до `/v1` включительно, `EVO_MODEL` — точный ID модели. Экспортируйте их в окружение. Ключ передайте серверу штатным хранилищем секретов. В примерах ниже для альф он доступен в `EVOLUTION_API_KEY`, для профиля пар с файловой авторизацией путь к файлу с правами 600 задан в `EVO_KEY_FILE`. Ключ нужен в процессе движка. Харнес отчётности читает уже рассчитанные артефакты.

### Альфы

Установите движок и проверьте среду на сервере.

```bash
cd "$HOME/research"
git clone --branch main https://github.com/iani-kuli/evolve_alpha.git
cd evolve_alpha
make install
make env
git rev-parse HEAD
bash scripts/run_alpha.sh --help
```

Расчёт стартовых портфелей и карточек финалистов опубликован в коммите движка `46ee3c08`. Установленную версию можно проверить командой `git merge-base --is-ancestor 46ee3c08 HEAD` (код 0 при наличии изменений). Путь к панели, бюджет, номер прогона, модель и торговую книгу задаёт квант. Для текущего исследовательского протокола используйте датированные входы по 2026-07-31 включительно. Пример ниже предполагает подготовленный YAML и исходную панель. Создайте новый выходной каталог панели, укажите его в `data.panel_dir` этого YAML. Детальный пример двух YAML, подготовки данных и вызова через неинтерактивный SSH приведён в [инструкции для evolve_alpha](evolve-alpha-workstation.md).

```bash
BASE_CFG=data/user/monitor_202607/run.yaml
CFG=data/user/monitor_202607/run-endpoint.yaml
RUN_ID=70001
: "${EVO_BASE_URL:?задайте корень API}" "${EVO_MODEL:?задайте ID модели}"
: "${EVOLUTION_API_KEY:?загрузите ключ в серверное окружение}"
export EVO_BASE_URL EVO_MODEL EVOLUTION_API_KEY
.venv/bin/python - "$BASE_CFG" "$CFG" <<'PYCFG'
import os, sys, yaml
from pathlib import Path

config = yaml.safe_load(Path(sys.argv[1]).read_text())
config["evolution"]["model"] = os.environ["EVO_MODEL"]
llm = config.setdefault("llm", {})
llm.update(base_url=os.environ["EVO_BASE_URL"].rstrip("/"),
           api_key_env="EVOLUTION_API_KEY", factory="", transport="")
with Path(sys.argv[2]).open("x") as dest:
    yaml.safe_dump(config, dest, allow_unicode=True, sort_keys=False)
PYCFG
.venv/bin/python scripts/check_llm.py --config "$CFG"
.venv/bin/python scripts/check_llm.py --config "$CFG" --structured
.venv/bin/python scripts/prepare_data.py --source data/panel_iss_last \
  --out data/user/monitor_202607/panel --periods-from "$CFG"
.venv/bin/python scripts/preflight.py --config "$CFG"
bash scripts/run_alpha.sh --name "$RUN_ID" --config "$CFG" --dry-run
bash scripts/run_alpha.sh --tmux --name "$RUN_ID" --config "$CFG"
```

Первая команда `check_llm` проверяет настройки. Вторая отправляет короткий запрос, разбирает ответ как структуру мутации и проверяет синтаксис полученного Python. Для собственного Chat Completions достаточно указанных модели, URL и имени переменной ключа. Проверьте, что серверный `.env` или окружение не переопределяет адрес, фабрику либо транспорт через `ALPHA_LLM_*`. Для следующего запуска с другим endpoint используйте новое имя YAML. Если протокол сервиса отличается, у движка также есть точки расширения `llm.transport` и `llm.factory`. [Контракт и примеры](https://github.com/iani-kuli/evolve_alpha/blob/main/docs/llm.md).

Подставьте свободный номер. Для промежуточных оценок используйте `postrun.portfolio_every_epochs` и, если требуется тест по эпохам, `postrun.portfolio_oos: true`. Для однократного теста в финале предусмотрен `--open-holdout`. Это альтернативные режимы запуска движка. После завершения используйте каталог `experiments/exp_<номер>` целиком. Для парной стратегии передайте каталог завершённого эксперимента `evolve_strategies` с его журналом поиска и штатными артефактами. Стартовые портфели альф добавляются только при наличии соответствующих расчётов.

### Запустить парную стратегию на сервере

У движка пар своя установка. Для свечного профиля CHMF/NLMK нужны Linux x86_64, Bash, tmux, Redis, uv и подготовленные входы из его документации. В новой серверной копии выполните

```bash
cd "$HOME/research"
git clone https://github.com/iani-kuli/evolve_strategies.git
cd evolve_strategies
uv venv --python 3.12.13 .venv-gigaevo-env-pairs
uv pip sync --python .venv-gigaevo-env-pairs/bin/python requirements/gigaevo_env_pairs.lock.txt
export PAIRS_PYTHON="$PWD/.venv-gigaevo-env-pairs/bin/python"
git rev-parse HEAD
: "${EVO_BASE_URL:?задайте корень API}" "${EVO_MODEL:?задайте ID модели}"
: "${EVO_KEY_FILE:?задайте путь к серверному файлу ключа}"
profile=(--variant time2020_final --model "$EVO_MODEL" --transport openai-compatible
         --base-url "$EVO_BASE_URL" --api-key-file "$EVO_KEY_FILE" --fitness sharpe_clip
         --parameter-selection r3u --calendar cut47 --selection-methodology high_pnl)
./START.sh candles-trainval print "${profile[@]}"
./START.sh candles-trainval start --check-only --run-id check01 "${profile[@]}"
```

В JSON от обоих вызовов проверьте `effective_config.provider`, `transport`, `base_url` и `model` внутри `effective_config`. При `structural_check_only` сеть ещё не проверена. Профиль `time2020_final` выбирает зарегистрированную модель по точному ID, например `gpt-6.1-sol`. Адрес и путь к ключу можно заменить. Для нового ID сначала нужен соответствующий профиль финальной методики. Текущий список содержит таблица `FINAL_MODELS`. [Выбор профиля](https://github.com/iani-kuli/evolve_strategies/blob/main/src/alpha_pairs_daily/candle_variants.py).

Одним запросом можно отдельно проверить авторизацию, наличие точного ID в `GET /v1/models` и ответ `POST /v1/chat/completions`. Следующий вызов читает ключ в окружение только дочернего процесса и сохраняет журнал в новом каталоге. При новом ID у самой транспортной пробы есть параметр `--model-config` для JSON с лимитами модели. Успех этой пробы и допуск модели к `time2020_final` проверяются отдельно.

```bash
probe=$(mktemp -d)
(
  set +x
  export EVOLUTION_API_KEY
  EVOLUTION_API_KEY=$(cat -- "$EVO_KEY_FILE") || exit 1
  PYTHONPATH=src:src/gigaevo_core "$PAIRS_PYTHON" scripts/mock_llm_endpoint.py \
    --provider openai-compatible --base-url "$EVO_BASE_URL" --model "$EVO_MODEL" \
    --api-key-env EVOLUTION_API_KEY --output "$probe/result"
)
```

Укажите пути приватных журналов и контекста, подготовьте заявление владельца и задайте бюджет согласно [инструкции движка пар](https://github.com/iani-kuli/evolve_strategies/blob/main/docs/LAUNCH.md). Пример воспроизводит параметры плана на 60 эпох. Для нового платного запуска подставьте согласованные бюджет, модель, транспорт, свободную метку и файл заявления. Выполните в серверной tmux-сессии

```bash
RUN_ID=fc01
plan=("${profile[@]}" --run-id "$RUN_ID"
      --epochs 60 --children-total 3000 --statement "runs/owner_${RUN_ID}.json")
./START.sh candles-trainval prepare "${plan[@]}" >"runs/$RUN_ID.prepare.log" 2>&1 &&
  ./START.sh candles-trainval start "${plan[@]}" >"runs/$RUN_ID.start.log" 2>&1
```

Дальше используйте путь к опубликованной папке эксперимента. Для повторной отрисовки существующего запуска достаточно его архива.

## 3. Выгрузить факты на сервере

В каталоге серверной копии харнеса задайте исходный архив. При каждом экспорте создавайте новый выходной каталог. Для пар изменяется только значение `RUN`. Если нужен конкретный объект из архива, передайте `--entity ID` на этом шаге.

```bash
cd "$HOME/research/alpha-factory"
RUN="$HOME/research/evolve_alpha/experiments/exp_70001"
# RUN="$HOME/research/evolve_strategies/experiments/имя_прогона"
mkdir -p "$HOME/report-exports"
PACKAGE=$(mktemp -d "$HOME/report-exports/evo.XXXXXXXX")
.venv/bin/python scripts/af.py evo-report --input "$RUN" --format machine --out "$PACKAGE"
printf '%s\n' "$PACKAGE"
```

Для живого запуска альф добавьте `--epoch latest` или `--epoch 5`, укажите новый каталог. В этом режиме экспортируется опубликованная точка и предшествующая история. Индивидуальные повторные расчёты и контрольные портфели появляются после финальной публикации. Для воспроизведения на другой машине нужны `report.json` и весь каталог `assets/`, если он создан. CSV также входят в серверный пакет. Можно перенести весь пакет одной командой.

## 4. Получить пакет и собрать отчёт на рабочем компьютере

```bash
cd "$HOME/research/alpha-factory"
SERVER=alpha-server
# Подставьте полный путь, напечатанный в шаге 3.
REMOTE_PACKAGE=/absolute/path/from/step-3
mkdir -p "$HOME/evo-reports"
LOCAL_JOB=$(mktemp -d "$HOME/evo-reports/job.XXXXXXXX")
mkdir "$LOCAL_JOB/input"
rsync -a "$SERVER:$REMOTE_PACKAGE/" "$LOCAL_JOB/input/"
.venv/bin/python scripts/af.py evo-report --input "$LOCAL_JOB/input" \
  --out "$LOCAL_JOB/report" --format both --human-detail both
```

Кванту передайте `$LOCAL_JOB/report/SUMMARY.pdf` и `REPORT.pdf`. Для одного короткого отчёта используйте `--format human --human-detail short`. Для машинного разбора основной файл — `report.json`; `metrics.csv` содержит оконные метрики портфеля, `components.csv` — строки по отдельному объекту и выборке, `candidates.csv` — показатели кандидатов. Выбор редакции PDF сохраняет полный объём машинного отчёта в режиме `both`.

Для отдельных рисунков используйте тот же каталог входа и новый каталог результата.

```bash
.venv/bin/python scripts/af.py evo-plot --input "$LOCAL_JOB/input" \
  --out "$LOCAL_JOB/figures" --kind horizon --kind test --kind evolution \
  --kind candidate-metrics --kind drawdown --kind ulcer-martin
```

Если в `report.json` заполнен массив `comparison_portfolios`, добавьте `--kind comparisons` для отдельных графиков контрольных портфелей. Графики `horizon` и `test` автоматически накладывают их на итоговый P&L. Точные пути к PNG вернёт `plots.json`.

## 5. Проверить выдачу

1. Сверьте `project`, `run_id`, `entity.id`, границы `windows`, валюту, базу и режим издержек. Для экспорта промежуточной точки проверьте также `checkpoint.epoch`.
2. Откройте саммари. В нём должны быть таблица хода эволюции и основные графики при наличии данных. Для `plots/metrics_children.png` сравните контрольную сумму исходной картинки с изображением `figures/candidate-metrics.png`. Объяснения пропусков находятся в конце.
3. В полном PDF иллюстрации идут перед справочником «Определения метрик» и большой таблицей «Все метрики». Окна называются IS, VAL и OOS. Отсутствующая оценка отличается от числового нуля.
4. Для финала альф сравните имена всех сидов с `initial_seeds/`, отобранных — с `seed_admission.json` (при пресете strong — `seed_admission_strong.json`), а финальные ID — с `selection_no_cluster.json`. Для каждого финального ID проверьте `selection.candidates[].windows.val` и доступный `.oos`. `evaluator.fitness` относится к штатной оценке сигнала. `execution.*` относится к его индивидуальной торговой книге. Для Stage 3 close применяются отдельные ключи `stage3.*`.
5. Серверные исходники для сверки — `finale/portfolio_comparisons.json`, `finale/component_metrics.csv` и `finale/component_evaluator.json`. Состав после статотбора рассчитывается отдельным запуском Stage 2 по семейству исходных сидов с теми же параметрами допуска. Финальный портфель и оба контроля используют общий календарь, капитал, модель исполнения и издержки. При нулевом числе прошедших сидов контроль остаётся в деньгах. Колонка Fitness у альф оценивает совокупный сигнал по штатной функции и книге прогона. Для несмежных блоков единый fitness по склеенным барам не выводится. Даты штатных индивидуальных карточек VAL и OOS находятся в `finale/component_evaluator.json` в полях `start` и `end`.
6. Если доступны только старые PNG или итоговые агрегаты, в отчёте можно отобразить только опубликованные числа. Новый расчёт альф выполните на сервере по исходным данным и конфигурации, сохранив старый прогон. При отсутствии тиков или баров для нужного окна оставьте исходный статус окна.

Локальная проверка объёма машинного снимка:

```bash
.venv/bin/python - "$LOCAL_JOB/report/report.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as source:
    r = json.load(source)
print(r["project"], r["run_id"], r["entity"]["id"])
print("Окна", [(w["role"], w["status"], w["period"]) for w in r["windows"]])
print("Контрольные портфели", [(b["id"], len(b.get("members", [])))
                              for b in r.get("comparison_portfolios", [])])
ids = set(r["selection"].get("portfolio_ids") or [])
for c in r["selection"].get("candidates", []):
    if c["id"] in ids:
        print(c["id"], {k: len(c.get("windows", {}).get(k, {})) for k in ("val", "oos")})
PY
```

## 6. Подключить другой движок

Оба скила работают с одним переносимым контрактом `evolution-report/1`. Адаптер на стороне экспорта отвечает за то, какие исходные поля образуют метрику, каковы её единицы и по каким датам она измерена. Шаблон читает общие поля. Источнику достаточно дать `windows`, известные ряды поиска, кандидатов и пути P&L. Опциональный `metric_definitions` сопоставляет имя метрики с коротким определением. Элемент `comparison_portfolios` имеет уникальные `id`, `label`, оконные `windows` и `pnl_paths`. Для каждого пути передаются `unit` и упорядоченные пары `[дата, приращение]`. Даты и единицы должны совпадать с одноимённым путём основного объекта. Сопоставимые капитал, исполнение и издержки подтверждает публикующий адаптер. Пример обычного пользовательского сигнала есть в [описании формата](evo-reporting.md).

## Проверенный пример поставки

На проверке использовались Linux x86_64, CPython 3.12.13, движок альф `46ee3c08`, движок пар `6d9fffa34` и исходный код отчётов NABLA `a7f9ec7`. Два отдельных клона харнеса исполняли роли сервера и ноутбука на одном хосте.

| Проверка | Результат |
|---|---|
| Новая установка клиента | Зависимости и SDK установлены в чистое окружение. `af.py verify` сверил 31 исходный файл. Минутный пример SBER дошёл от свечей до сделок, PDF и JSON. |
| Эволюция альф | Собственный тестовый HTTP-сервис реализовал Chat Completions и структурированные ответы. Движок завершил две эпохи на синтетической панели, записал обе контрольные точки и допустил пять альф в финал. Проверка покрывает маршрут вызова, схему мутации, оценку и публикацию. |
| Парный движок | `print` и `start --check-only` приняли замену URL при профиле `gpt-6.1-sol`. Штатная транспортная проба вызвала тот же тестовый endpoint и получила ответ. Для проверки публикации взят готовый парный эксперимент на 60 эпох. |
| Возврат результатов | Серверный CLI по SSH создал два машинных пакета. После передачи только `report.json` и `assets/` через rsync клиент воспроизвёл оба PDF, CSV и отдельные PNG. Хеши полученных исходников и значения окон сверены. |

В штатном наборе NABLA выполнены 136 тестов, один пропущен. На указанном коммите пар в трёх проверенных модулях прошли 112 тестов, девять завершились ошибкой. Шесть ожидают прежние поля учётного журнала `limit` и `blocked`, три сверяют другую редакцию документа методологии, перечня моделей и снимка промптов. Для приёмки конкретной установки повторите транспортную пробу с её адресом и ID и проверьте счётчики реально завершённого запуска.
