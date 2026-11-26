# Alpha Factory на рабочем компьютере, evolve_alpha на сервере

Инструкция для LLM на рабочем компьютере кванта. На компьютере запускаются харнес Alpha Factory и его навыки `evo-report` и `evo-plot`. На Linux-сервере работают движок, Redis, статистический допуск и симулятор портфеля. Связь между ними файловая. Команда запуска идёт через SSH, опубликованные точки возвращаются через rsync. Для построения отчёта на компьютере достаточно результатов из каталога эксперимента.

## Подготовить компьютер

В терминале с Python 3.12, Git, SSH и rsync (для Windows подойдёт WSL) выполните команды. Для существующей копии обновите ветку командой `git pull --ff-only` в её рабочем дереве.

```sh
git clone --branch feature/evo-report-plot https://github.com/feD0s/alpha-factory.git
cd alpha-factory
```

В новой копии создайте окружение одним из двух способов. Со стандартным модулем `venv` выполните

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-demo.lock.txt
```

На Linux без `ensurepip` используйте `uv` с тем же файлом зависимостей

```sh
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements-demo.lock.txt
```

Проверьте обе команды харнеса

```sh
.venv/bin/python scripts/af.py evo-report --help
.venv/bin/python scripts/af.py evo-plot --help
```

Откройте корень этого проекта в клиенте агента. Инструкции находятся в [.agents/skills/evo-report](../.agents/skills/evo-report/SKILL.md) и [.agents/skills/evo-plot](../.agents/skills/evo-plot/SKILL.md). Если клиент не обнаружил навык автоматически, LLM может прочитать соответствующий файл и вызвать тот же CLI. Для сверки версий сохраните вывод `git rev-parse HEAD` в обеих копиях.

Используйте рабочий SSH-профиль оператора. В примерах его локальное имя — `alpha-server`. Замените его своим alias из SSH-конфигурации и проверьте `ssh alpha-server pwd`. В командах ниже `SERVER_REPO` — путь к серверной копии, абсолютный или относительно домашнего каталога SSH-пользователя. Выберите свободный путь, если каталог `~/evolve_alpha` уже занят.

## Подготовить сервер

Войдите командой `ssh alpha-server`. В новом каталоге выполните следующие команды. Если сервер уже обслуживает прогоны из рабочей копии с незакоммиченными изменениями, создайте отдельную копию и подставьте её путь также в команды запуска и переноса.

```sh
SERVER_REPO=evolve_alpha
git clone --branch main https://github.com/iani-kuli/evolve_alpha.git "$SERVER_REPO"
cd "$SERVER_REPO"
make install
make env
bash scripts/run_alpha.sh --help
```

Настройте принятый в этом окружении LLM-транспорт и ключ только на сервере. Для собственного OpenAI-совместимого endpoint задайте в YAML модель, адрес и имя переменной ключа. До запуска проверьте ответ именно этой модели командой `scripts/check_llm.py --config <yaml> --structured`. [Готовые команды](evo-report-operator.md#альфы). Redis запускается локально самим лончером. Для запуска с `--tmux` на сервере нужен tmux.

Следующий пример создаёт два YAML в новом каталоге. Он задаёт обучение за 2021–2023, валидацию за 2024 и наблюдаемый OOS с 2025-01-01 по 2026-07-31 включительно. Данные раньше 2021 года дают прогрев признаков и историю для скользящего месячного пересмотра. Состав допустимых альф определяет Stage 2, параметры месячного отбора, VWAP, комиссия и лимиты ликвидности берутся из файла стратегии. Заём акций в net-сценарии фиксирован на 2% годовых по календарному времени. Параметры модели, пула и бюджета в примере наследуются из `configs/run.yaml`. Перед настоящим запуском сверьте их с заданием кванта.

```sh
.venv/bin/python - <<'PY'
from pathlib import Path
import yaml

out = Path("data/user/monitor_202607")
out.mkdir(parents=True, exist_ok=False)
strategy = yaml.safe_load(Path("configs/variants/finale.yaml").read_text())
strategy["strategy"]["costs"]["borrow_rate_annual"] = 0.02
(out / "strategy.yaml").write_text(yaml.safe_dump(strategy, sort_keys=False))
run = yaml.safe_load(Path("configs/run.yaml").read_text())
run["data"].update(panel_dir=str(out / "panel"), sim_start="2021-01-01",
                   train_end="2023-12-31", val_start="2024-01-01", val_end="2024-12-31",
                   test_start="2025-01-01", test_end="2026-07-31",
                   fit_exclude="", fit_exclude_embargo=0)
run["postrun"].update(strategy_config=str(out / "strategy.yaml"), portfolio_every_epochs=5,
                      portfolio_weighting="linear_raw", portfolio_oos=True)
(out / "run.yaml").write_text(yaml.safe_dump(run, sort_keys=False))
PY
CFG=data/user/monitor_202607/run.yaml
.venv/bin/python scripts/prepare_data.py --source data/panel_iss_last \
  --out data/user/monitor_202607/panel --periods-from "$CFG"
.venv/bin/python scripts/preflight.py --config "$CFG"
```

`--periods-from` отсекает более поздние наблюдения до пересчёта признаков и физически формирует train/val/test. Исходные данные сохраняются. Проверьте реальные границы каждого parquet. Поставляемый источник `data/panel_iss_last` в проверенной версии заканчивается 1 июня 2026 года. Для отчёта по конец июля подставьте доступный на сервере источник, покрывающий июль. Для собственной схемы CSV или Parquet используйте [импорт данных](https://github.com/iani-kuli/evolve_alpha/blob/main/docs/data.md#user-data-import). Отчёт показывает даты фактических торговых сессий.

## Запустить и прочитать контрольную точку

На рабочем компьютере задайте тот же путь, который выбрали на сервере. Команда проверки выводит версию серверной копии, расположение tmux и доступные флаги портфеля. Неинтерактивная SSH-оболочка может получить другой `PATH`. В примере в него включён `~/.local/bin` на сервере. Задайте свободный числовой номер. Значение ниже служит примером. С рабочего компьютера запустите сначала dry-run, затем согласованный исследовательский прогон.

```sh
SERVER_REPO=evolve_alpha
RUN_ID=70001
ssh alpha-server "export PATH=\$HOME/.local/bin:\$PATH && cd '$SERVER_REPO' && git rev-parse HEAD && command -v tmux && bash scripts/run_alpha.sh --help | grep -- --portfolio-"
ssh alpha-server "export PATH=\$HOME/.local/bin:\$PATH && cd '$SERVER_REPO' && bash scripts/run_alpha.sh --name $RUN_ID --config data/user/monitor_202607/run.yaml --dry-run"
ssh alpha-server "export PATH=\$HOME/.local/bin:\$PATH && cd '$SERVER_REPO' && bash scripts/run_alpha.sh --tmux --name $RUN_ID --config data/user/monitor_202607/run.yaml"
```

`--portfolio-every-epochs 5`, `--portfolio-weighting linear_raw` и `--portfolio-oos` — CLI-эквиваленты полей в примере. Интервал означает завершённые эпохи 5, 10, 15 и далее. В каждой из них наблюдатель фиксирует доступный архив, повторяет статистический допуск и строит VWAP-портфель. Веса линейны по смеси нормированных сигналов, сумма модулей целевых весов равна единице до ограничений исполнения. При месячном отборе состав пересматривается по уже доступной истории и внутри OOS. Значение `topk` включает дискретную книгу. Если убрать `portfolio_oos` из YAML, периодические отчёты будут содержать IS и VAL. Отдельный флаг `--open-holdout` предназначен для однократной проверки Stage 3.

Скопируйте опубликованные точки. Команду rsync можно повторять во время прогона. Локальный каталог создавайте отдельно для каждого номера и сервера. Фильтр переносит готовые результаты и записи об ошибках; промежуточные каталоги сборки и код кандидатов в `inputs/` остаются на сервере.

```sh
SERVER_REPO=evolve_alpha
RUN_ID=70001
LOCAL_RUN="$PWD/experiments/remote/alpha-server/exp_$RUN_ID"
mkdir -p "$LOCAL_RUN/portfolio_epochs"
rsync -a --include='/epoch_*/***' --include='/errors/***' --exclude='*' \
  "alpha-server:$SERVER_REPO/experiments/exp_$RUN_ID/portfolio_epochs/" "$LOCAL_RUN/portfolio_epochs/"
OUT=$(mktemp -d)
.venv/bin/python scripts/af.py evo-report --input "$LOCAL_RUN" --epoch latest --out "$OUT/paper"
.venv/bin/python scripts/af.py evo-plot --input "$OUT/paper" --out "$OUT/plots" --kind epoch-ratios
```

Для отдельной отсечки замените `latest` номером, например `--epoch 10`. При первом копировании или параллельном просмотре дождитесь завершения rsync до вызова CLI. Если опубликованных точек ещё нет, проверьте `experiments/exp_<N>/portfolio_epochs.log` на сервере. У точки с нулевым допуском есть статус и пустой портфель. Ошибка последней эпохи выводится с её причиной. Для следующей сборки укажите новый выходной каталог.

Передайте кванту `SUMMARY.pdf` или `REPORT.pdf`. В `metrics.csv` находятся исходные показатели по каждому окну. В `report.json` проверьте `checkpoint.epoch`, `checkpoint.admitted`, `protocol.book.weighting`, `protocol.costs`, фактические даты в `windows` и `epoch_ratios`. Для каждой пары IS/VAL или IS/OOS сохраняются исходные значения и отношение. Нулевой знаменатель даёт `null`; для отрицательного IS отношение определено для просадки по принятому правилу отчёта. Средний дневной максимальный вес берётся после неттинга по бумаге, относительно NAV, с учётом денежных дней. Доступность оценки OOS указана в поле `status` соответствующего окна.

После окончания поиска можно скопировать весь `experiments/exp_<N>/` и вызвать `evo-report` без `--epoch`. Финальный состав определяется по архиву после завершения движка и может включать дополнительные завершившиеся оценки. Для финального портфеля в новом серверном каталоге выполните `evo-report --format machine` без параметра эпохи. Для промежуточной точки добавьте `--epoch latest`. Перенесите `report.json` и `assets/`. Экспорт промежуточной точки содержит выбранную эпоху и историю доступных точек. На компьютере передайте каталог снимка в `--input` без `--epoch`.

[Полный маршрут для локальной LLM, включая парные стратегии и финальные портфели](evo-report-operator.md)
