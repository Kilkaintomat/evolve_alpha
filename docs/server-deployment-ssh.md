# Как развернуть evolve_alpha по SSH и забрать отчёт

Рабочий ноутбук может быть **Windows x64 или Linux x86_64**. Сервер эволюции — **Linux x86_64**. На нём выполняются эволюция, запросы к LLM и экспорт результатов. Ноутбук запускает NABLA и собирает графики и PDF без обращения к LLM.

## Обновить скиллы в установленной банковской сборке

Для банковской сборки `a3c48f6` или `9fdbb1e` достаточно одного файла размером 150 008 байт. Войдите в GitHub под учётной записью с правом записи в `Kilkaintomat/evolve_alpha`. В разделе **Releases** откройте черновик «Скиллы GigaCode для банковской сборки» для ветки `feature/evo-report-plot` и скачайте `nabla-bank-skills.pyz` из **Assets**. [Релизы evolve_alpha](https://github.com/Kilkaintomat/evolve_alpha/releases)

Сохраните пакет в `/tmp/nabla-bank-skills.pyz` на Linux-сервере и выполните из корня установленного evolve_alpha:

```bash
echo 'ea11030bbe8e0762a29f2d0ab06d6c57b56630f681c44a9afd440db75fee4996  /tmp/nabla-bank-skills.pyz' | sha256sum -c - &&
python3 /tmp/nabla-bank-skills.pyz --root . --check &&
python3 /tmp/nabla-bank-skills.pyz --root .
```

Откройте папку `nabla/` в новой сессии GigaCode и введите `/skills`. [Состав пакета и проверка установки](../nabla/docs/bank-skills.md)

## Развернуть полную сборку

| Система ноутбука | Отправить ZIP | Настроить и запустить движок | Забрать отчёт |
| --- | --- | --- | --- |
| Windows | [1А · PowerShell и scp](#windows-upload) | [2–3 · Bash на сервере](#linux-engine) | [4А · PowerShell](#windows-download) |
| Linux | [1Б · Bash и rsync](#linux-upload) | [2–3 · Bash на сервере](#linux-engine) | [4Б · Bash](#linux-download) |

| Что | Откуда и куда |
| --- | --- |
| ZIP ветки `feature/evo-report-plot` | С ноутбука в новую папку `~/evo-releases/release.*/` на сервере. После распаковки код лежит в `app/` |
| Рыночная панель и стартовый пул | В ZIP есть пример панели и пулы. Собственные данные укажите серверным путём или скопируйте отдельно |
| URL, модель и ключ | URL и ID модели записываются в серверный YAML. Ключ берётся из переменной окружения серверной сессии |
| Результат | Движок пишет в `app/experiments/exp_<номер>/`. На ноутбук скачивается только подготовленный каталог `app/exports/exp_<номер>_final/` |

<a id="windows-upload"></a>

## 1А. Windows — отправить поставку

Скачайте ZIP, распакуйте его на ноутбуке и откройте **PowerShell в папке с `start-nabla.ps1`**. Для передачи нужны Windows OpenSSH Client и служба SSH с поддержкой передачи файлов на Linux-сервере, для распаковки там нужен `unzip`. В `$Server` укажите `пользователь@адрес` или профиль из `$HOME\.ssh\config`. Этот же профиль подходит для нестандартного порта или собственного ключа. [Скачать ZIP](https://github.com/Kilkaintomat/evolve_alpha/archive/refs/heads/feature/evo-report-plot.zip) · [OpenSSH для Windows](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh-overview)

```powershell
$Server = 'alpha-server'
$Archive = (Get-Item -LiteralPath "$HOME\Downloads\evolve_alpha-feature-evo-report-plot.zip" -ErrorAction Stop).FullName
Get-Command ssh.exe, scp.exe -ErrorAction Stop
ssh.exe $Server hostname
if ($LASTEXITCODE -ne 0) { throw 'SSH connection failed' }
```

Передайте исходный ZIP целиком. Сохраните напечатанный `$Deploy` для скачивания результата. Он задаётся относительно домашней папки на сервере.

```powershell
$Deploy = ssh.exe $Server 'mkdir -p evo-releases && mktemp -d evo-releases/release.XXXXXXXX'
if ($LASTEXITCODE -ne 0 -or $Deploy -notmatch '^evo-releases/release\.[a-zA-Z0-9]+$') { throw 'Release creation failed' }
Write-Output "Deploy = $Deploy"
scp.exe $Archive "${Server}:$Deploy/bundle.zip"
if ($LASTEXITCODE -ne 0) { throw 'ZIP upload failed' }
ssh.exe $Server "cd '$Deploy' && unzip -q bundle.zip && mv -- */ app && test -f app/start-nabla.sh"
if ($LASTEXITCODE -ne 0) { throw 'Server extraction failed' }
```

Если исходная панель есть только на ноутбуке, скопируйте её файлы следующим блоком. При уже доступной серверу панели переходите сразу ко входу по SSH. [Формат панели](data.md#user-data-import)

```powershell
$LocalPanel = 'C:\market data\panel'
ssh.exe $Server "mkdir -p '$Deploy/app/data/user/source'"
if ($LASTEXITCODE -ne 0) { throw 'Panel directory creation failed' }
Get-ChildItem -LiteralPath $LocalPanel -File -Force -ErrorAction Stop | ForEach-Object {
    scp.exe $_.FullName "${Server}:$Deploy/app/data/user/source/"
    if ($LASTEXITCODE -ne 0) { throw "Upload failed: $($_.Name)" }
}
```

Войдите на сервер. Команда откроет **Bash на Linux** в корне поставки. Выполните в нём [шаги 2 и 3](#linux-engine). Команда `exit` после экспорта вернёт вас в PowerShell к [шагу 4А](#windows-download).

```powershell
ssh.exe -t $Server "cd '$Deploy/app' && exec bash"
```

<a id="linux-upload"></a>

## 1Б. Linux — отправить поставку

Откройте приватный репозиторий под своей учётной записью, скачайте ZIP и распакуйте его также на ноутбуке. Откройте Bash в локальной папке с `start-nabla.sh`. Для передачи нужны SSH-доступ и rsync на обеих машинах, для распаковки на сервере нужен unzip. В `SERVER` укажите SSH-профиль из `~/.ssh/config` или `пользователь@адрес`. В `ARCHIVE` укажите путь к скачанному файлу. [Скачать ZIP ветки](https://github.com/Kilkaintomat/evolve_alpha/archive/refs/heads/feature/evo-report-plot.zip)

```bash
SERVER=alpha-server
ARCHIVE="$HOME/Downloads/evolve_alpha-feature-evo-report-plot.zip"
ssh "$SERVER" hostname
```

Следующий блок создаёт отдельный каталог для поставки. Сохраните напечатанный путь `DEPLOY` для повторного входа и скачивания результатов. ZIP помещается рядом с `app/`. Для повторной передачи после обрыва используйте тот же `DEPLOY`.

```bash
DEPLOY=$(ssh "$SERVER" 'cd "$HOME" && mkdir -p evo-releases && mktemp -d evo-releases/release.XXXXXXXX') &&
  printf 'DEPLOY=%s\n' "$DEPLOY" &&
  rsync -aP -e ssh -- "$ARCHIVE" "$SERVER:$DEPLOY/bundle.zip" &&
  ssh "$SERVER" "cd '$DEPLOY' && unzip -q bundle.zip && mv -- */ app && test -f app/start-nabla.sh"
```

Если панель уже есть на сервере, сохраните её абсолютный путь для шага 2. Если она только на ноутбуке, следующий **необязательный** блок копирует каталог с `train.parquet`, `val.parquet`, `test.parquet` и сопутствующими файлами. Для исходных данных в другой схеме есть отдельный импортёр. [Формат панели и импорт](data.md#user-data-import)

```bash
LOCAL_PANEL=/путь/к/исходной/панели
ssh "$SERVER" "mkdir -p '$DEPLOY/app/data/user/source'" &&
  rsync -aP -e ssh -- "$LOCAL_PANEL/" "$SERVER:$DEPLOY/app/data/user/source/"
```

Войдите в распакованную папку. Следующие два раздела выполняются в открывшейся серверной оболочке.

```bash
ssh -t "$SERVER" "cd '$DEPLOY/app' && exec bash"
```

<a id="linux-engine"></a>

## 2. Linux-сервер — установить движок и подготовить прогон

На сервере нужны Bash, GNU Make, `uv`, `tmux`, совместимый с комплектом glibc (2.28+) и доступ к Python 3.12 и пакетам из `requirements.runtime.lock.txt` через индекс, внутреннее зеркало или подготовленный кеш. Для установки из заранее заполненного кеша uv задайте его абсолютный путь в серверной переменной `UV_CACHE_DIR`. Архив содержит отдельное офлайн-окружение NABLA для экспорта. Лончер сам поднимает Redis для эксперимента. Он ищет `redis-server` в `PATH` и в установленном `.venv/bin/`. Для другого расположения задайте `ALPHA_REDIS_SERVER`.

```bash
export PATH="$HOME/.local/bin:$PATH"
command -v uv && command -v tmux && make install && make env && bash start-nabla.sh
```

Введите доступный **с сервера** базовый URL своего OpenAI-совместимого API (включая `/v1`, если его использует сервис), точный ID модели и ключ. Если ключ уже предоставлен менеджером секретов в переменной `EVOLUTION_API_KEY`, команда использует его. Интерактивный ввод ключа скрыт.

```bash
read -rp 'Базовый URL API: ' EVO_BASE_URL
read -rp 'ID модели: ' EVO_MODEL
if [[ -z ${EVOLUTION_API_KEY:-} ]]; then
  read -rsp 'Ключ API: ' EVOLUTION_API_KEY
  printf '\n'
fi
export EVO_BASE_URL EVO_MODEL EVOLUTION_API_KEY
```

Ниже пример для **проверки установки** на трёх встроенных сидах. Он задаёт две эпохи с двумя кандидатами и одним параллельным запросом, сохраняет портфель и наблюдаемые IS/VAL/OOS после каждой эпохи. Число кандидатов задаёт параметр движка и не гарантирует число запросов к API. Для рабочего запуска укажите в копии YAML согласованные пул, стратегию и бюджет. Пользовательский пул размещается в `src/seed_pools/<имя>/`, его имя задаётся в `evolution.seeds`. [Параметры прогона](configuration.md)

```bash
mkdir -p data/user
JOB=$(mktemp -d data/user/ssh-run.XXXXXXXX)
CFG="$JOB/run.yaml"
.venv/bin/python - "$JOB" <<'PY'
import os
import sys
from pathlib import Path

import yaml

job = Path(sys.argv[1])
base_url = os.environ["EVO_BASE_URL"].strip().rstrip("/")
model = os.environ["EVO_MODEL"].strip()
if not base_url or not model:
    raise SystemExit("Укажите URL и ID модели")
strategy = yaml.safe_load(Path("configs/variants/finale.yaml").read_text())
strategy["strategy"]["costs"]["borrow_rate_annual"] = 0.02
(job / "strategy.yaml").write_text(yaml.safe_dump(strategy, sort_keys=False))
run = yaml.safe_load(Path("configs/run.yaml").read_text())
run["evolution"].update(model=model, seeds="examples", epochs=2, candidates=2, parallel=1, dags=1)
run["llm"].update(base_url=base_url, api_key_env="EVOLUTION_API_KEY", factory="", transport="")
run["data"].update(panel_dir=str(job / "panel"), sim_start="2021-01-01",
                   train_end="2023-12-31", val_start="2024-01-01", val_end="2024-12-31",
                   test_start="2025-01-01", test_end="2026-07-31", fit_exclude="", fit_exclude_embargo=0)
run["postrun"].update(strategy_config=str(job / "strategy.yaml"), portfolio_every_epochs=1,
                      portfolio_oos=True, portfolio_weighting="linear_raw")
(job / "run.yaml").write_text(yaml.safe_dump(run, sort_keys=False))
PY
printf 'CFG=%s\n' "$CFG"
```

Подготовьте датированную панель. Выберите ровно один источник в `SOURCE`. Поставляемая панель заканчивается **1 июня 2026**. Для рабочего отчёта по 31 июля 2026 укажите свою панель с покрытием до этой даты. `--periods-from` ограничивает вход до расчёта признаков и разбивает данные на train, validation и test. Команда `--structured` затем отправляет пробный запрос модели. Для серверной сессии с прежними настройками проверьте, что переменные `ALPHA_LLM_*` указывают на выбранный транспорт.

```bash
SOURCE=data/panel_iss_last          # встроенная панель для проверки
# SOURCE=data/user/source          # панель, переданная с ноутбука
# SOURCE=/srv/market/alpha-panel   # панель, доступная на сервере
.venv/bin/python scripts/prepare_data.py --source "$SOURCE" --out "$JOB/panel" --periods-from "$CFG" &&
  .venv/bin/python scripts/preflight.py --config "$CFG" &&
  .venv/bin/python scripts/check_llm.py --config "$CFG" --structured
```

## 3. Сервер — запустить эволюцию и выгрузить результат

Задайте свободный числовой `RUN_ID`. Проверьте и каталог эксперимента, и имя сессии tmux — сессии общие для всех копий под одним серверным пользователем. Выполните из той же оболочки, где задали ключ. Проверьте модель, панель, пул и бюджет в плане. Если план верен, выполните второй блок. Сессия `tmux` продолжит работу после разрыва SSH.

```bash
RUN_ID=70001
if [[ -e "experiments/exp_$RUN_ID" ]] || tmux has-session -t "=alpha_exp$RUN_ID" 2>/dev/null; then
  printf 'Номер %s занят. Задайте другой RUN_ID и повторите проверку.\n' "$RUN_ID"
else
  bash scripts/run_alpha.sh --name "$RUN_ID" --config "$CFG" --dry-run
fi
```

```bash
bash scripts/run_alpha.sh --name "$RUN_ID" --config "$CFG" --tmux
```

Состояние и последние строки журнала доступны и после повторного входа в `$DEPLOY/app`. В новой оболочке снова задайте `RUN_ID`. Успешное завершение отмечено в журнале строкой «готово: эксперимент». Проверьте также строку `stages with errors: 0` в итоге постобработки.

```bash
tmux ls
tail -n 40 "experiments/logs/exp${RUN_ID}_launch.log"
```

После завершения постобработки соберите машинный пакет. В нём будут `report.json`, таблицы CSV и доступные изображения в `assets/`. Для промежуточной выгрузки во время работы добавьте `--epoch latest` и выберите другое имя, например `exports/exp_${RUN_ID}_checkpoint_01`. Сохраните номер прогона и имя экспорта.

```bash
PACKAGE="exports/exp_${RUN_ID}_final"
mkdir -p exports &&
  bash start-nabla.sh evo-report --input "experiments/exp_$RUN_ID" --format machine --out "$PACKAGE"
```

<a id="windows-download"></a>

## 4А. Windows — забрать пакет и собрать PDF

После `exit` выполните блок **на ноутбуке в PowerShell**, из папки с `start-nabla.ps1`. В новом терминале снова задайте `$Server` и `$Deploy` из шага 1А. Подставьте фактический номер эксперимента. Команда скачает весь экспорт, включая `report.json`, CSV и сохранённые изображения. Для промежуточной эпохи измените `$Package` на имя её экспорта.

```powershell
$RunId = 70001
$Package = "exports/exp_${RunId}_final"
$Result = Join-Path $PWD ("result-exp_${RunId}." + [guid]::NewGuid().ToString('N').Substring(0, 8))
$null = New-Item -ItemType Directory -Path $Result -ErrorAction Stop
$Snapshot = Join-Path $Result 'input'
scp.exe -r "${Server}:$Deploy/app/$Package" $Snapshot
if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath "$Snapshot/report.json")) { throw 'Report download failed' }
.\start-nabla.ps1 evo-report --input $Snapshot --out "$Result/report" --format both --human-detail both
if ($LASTEXITCODE -ne 0) { throw 'Report rendering failed' }
Get-Item -LiteralPath "$Result/report/SUMMARY.pdf", "$Result/report/REPORT.pdf", "$Result/report/report.json"
```

Чтобы открыть краткий отчёт и отдельно выгрузить графики P&L и просадки, выполните

```powershell
Invoke-Item -LiteralPath "$Result/report/SUMMARY.pdf"
.\start-nabla.ps1 evo-plot --input $Snapshot --out "$Result/plots" --kind horizon --kind drawdown
```

<a id="linux-download"></a>

## 4Б. Linux — забрать пакет и собрать PDF

Выйдите из SSH командой `exit`. В исходном локальном терминале сохранились `SERVER` и `DEPLOY`. Если открыли новый терминал, перейдите в локальную папку с `start-nabla.sh`, задайте `SERVER` и подставьте сохранённый путь в `DEPLOY`. Номер прогона и имя экспорта должны совпадать с серверными.

```bash
RUN_ID=70001
PACKAGE="exports/exp_${RUN_ID}_final"
RESULT=$(mktemp -d "$PWD/result-exp_${RUN_ID}.XXXXXXXX")
rsync -aP -e ssh -- "$SERVER:$DEPLOY/app/$PACKAGE/" "$RESULT/input/" &&
  bash start-nabla.sh evo-report --input "$RESULT/input" --out "$RESULT/report" --format both --human-detail both &&
  printf 'Краткий PDF: %s\nПолный PDF: %s\nJSON для LLM: %s\n' \
    "$RESULT/report/SUMMARY.pdf" "$RESULT/report/REPORT.pdf" "$RESULT/report/report.json"
```

Для отдельных графиков используйте тот же пакет. Данные рынка, архив кандидатов, ключ модели и серверное Python-окружение для этого на ноутбуке не требуются.

```bash
bash start-nabla.sh evo-plot --input "$RESULT/input" --out "$RESULT/plots" --kind horizon --kind drawdown
```
