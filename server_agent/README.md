# server_agent — задания для сервера без прямого доступа

Рабочая машина и сервер `ecs-c012nh` не видят друг друга напрямую: сервер доступен только
через PAM под корпоративным VPN, который несовместим с VPN для Claude. Единственный общий
канал — GitHub. Этот каталог и `scripts/server_agent.sh` превращают ветку `server-agent`
в очередь заданий.

## Как это работает

- На сервере в фоне крутится `scripts/server_agent.sh`: раз в минуту делает `git fetch` +
  `rebase` на `origin/server-agent`, запускает новые задания из `jobs/`, публикует
  `results/` коммитами в ту же ветку.
- Рабочая машина коммитит в `server-agent` код и файлы `jobs/<id>.sh`, потом читает
  `results/<id>/`. Сервер пишет только в `results/`, рабочая машина никогда — поэтому
  `rebase` проходит без конфликтов.
- `results/_agent/heartbeat` — пульс: время, нагрузка, идущие задания, HEAD сервера.
  В простое обновляется раз в 30 минут, при работающем задании — раз в 5 минут вместе
  с логами.

## Контракт задания

`jobs/<id>.sh`, где `<id>` = `NNN_имя` (номер задаёт порядок). Выполняется `bash` из корня
репозитория, потоки BLAS уже зажаты в 1. Доступные переменные:

| переменная | значение |
|---|---|
| `JOB_ID` | имя задания |
| `RESULT_DIR` | `server_agent/results/<id>` — сюда небольшие артефакты (csv/json/md), они уйдут в git |
| `ARTIFACT_DIR` | `~/pavel/artifacts/<id>` — сюда тяжёлое, в git не попадает |

В `results/<id>/` сервер кладёт: `started`, `host`, `pgid`, `running` (пока идёт),
`log.txt` (stdout+stderr), `exit_code`, `done`, `published`. Файл `jobs/<id>.cancel`
останавливает идущее задание (SIGTERM группе процессов), файл `server_agent/STOP` —
сам цикл.

Логи в git: держите stdout умеренным, подробное — в `$ARTIFACT_DIR`.

## Запуск на сервере (один раз)

```bash
mkdir -p ~/pavel && cd ~/pavel
git clone -b server-agent git@github.com:iani-kuli/evolve_alpha.git
cd evolve_alpha
git config user.name "pam-vokhmyanin (ecs-c012nh)"
git config user.email "Vokhmyanin@airi.net"
nohup setsid bash scripts/server_agent.sh > ~/pavel/agent.out 2>&1 &
```

Проверка: `tail ~/pavel/agent.out` — строка `agent up`; через минуту в ветке появится
`results/000_smoke/`. Окружение собирает задание `001_setup_venv` (долго, ставит полный
`requirements.lock.txt`).

Ещё не решено: панель `data/panel` на сервере лежит в `/home/kulichenko/...`, куда у
`pam-vokhmyanin` нет доступа. Либо ACL от админа, либо перенос 269 МБ через SFTP PAM.
