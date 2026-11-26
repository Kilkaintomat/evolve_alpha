# Демо с агентом. При каком отклонении открывать CHMF–NLMK?

Квант проверяет, стоит ли ждать более сильного расхождения цен перед входом. Сначала запустите зарегистрированный минутный baseline, затем поднимите порог входа с 1,0σ до 1,5σ. До просмотра результатов договоритесь принять изменение, если комиссии снизятся, просадка не вырастет и итоговый PnL сохранится или увеличится.

> Проведи демо по docs/agent-led-demo.md. Работаем с исторической минутной стратегией pairs-minute-baseline на локальных данных. Выполни только шаг 1. Объясни на примере CHMF–NLMK, что такое одно стандартное отклонение и как из него получается сигнал. После каждого шага покажи результат и путь к файлам, затем жди моей команды «дальше».

Один шаг на сообщение. Все команды выполняй из корня NABLA. В каталоге сессии D веди `state.json` с путём к D, текущим шагом, статусом, командами, кодами возврата и путями к результатам. В новом терминале восстанови D из состояния. Перед запуском запиши `running`, после проверки — `complete`, `failed` или `blocked`. На «стоп» сохрани состояние, на вопрос ответь без перехода дальше. Для повтора создай новый каталог попытки, укажи его в состоянии и возьми из предыдущей попытки только проверенные входы и результаты предшествующих шагов. Выходы команд должны быть новыми.

### 1. Как стратегия видит расхождение?

```sh
mkdir -p workspaces/demos
D=$(mktemp -d workspaces/demos/sigma-pair-XXXXXXXX)
.venv/bin/python scripts/af.py verify
```

Открой [карточку пары](../strategies/pairs-minute/README.md) и [функцию apply](../strategies/pairs-minute/baseline/candidate.py). Каждую завершённую минуту сравниваем отношение цен с дивидендными поправками со средним за **60 предыдущих торговых сессий**. Стандартное отклонение σ берём из того же дневного контекста. Например, при среднем 8,0 и σ = 0,2 верхний порог baseline равен 8,2. Из нулевой позиции при достижении порога стратегия хочет продать CHMF и купить NLMK. При падении отношения до нижнего порога направления меняются местами. Внутри полосы ±0,7σ режим равен нулю. Конкретное действие зависит также от предыдущего режима и состояния позиции. Покажи [правила переходов](../strategies/pairs-minute/baseline/position_policy.py). Остановись.

### 2. За какой период проверяем?

Для [конфигурации показа](../experiments/demo/n60-open-carry.json) нужны годовые файлы обеих бумаг за 2014 и 2015 годы и исходный контекст. Проверь их на диске и прочитай реальные границы:

```sh
.venv/bin/python - <<'PY'
import json
from pathlib import Path
cfg = json.loads(Path("experiments/demo/n60-open-carry.json").read_text())
ctx = json.loads(Path(cfg["context"]).read_text())
dates = ctx["eligible_dates"][:cfg["days"]]
assert len(dates) == 341 and ctx["pair"] == "CHMF-NLMK"
for symbol in ("CHMF", "NLMK"):
    for year in sorted({d[:4] for d in dates}):
        path = Path(cfg["data_root"], symbol, year + ".csv")
        assert path.is_file(), path
print("Первое обучающее окно:", dates[0], dates[239])
print("Проверка:", dates[240], dates[-1])
PY
```

Назови период кванту. Первые 240 дат используются для обучения, следующие максимум 20 — для проверки. Окно сдвигается на 20 сессий, деньги и позиции переносятся. Одна попытка на окно фиксирует выбранные пороги для обоих прогонов. Если входов нет, назови недостающие файлы по [схеме размещения](../integrations/local-datasets/README.md) и остановись. По отдельной просьбе можно показать [короткую выгрузку gRPC](../.agents/skills/data-download/SKILL.md). Для этого исследования всё равно нужны история и 60-сессионный контекст.

### 3. Что произошло после первого сигнала?

```sh
.venv/bin/python scripts/af.py run pairs-minute-baseline --config experiments/demo/n60-open-carry.json --output "$D/baseline"
```

Открой `baseline/report.md` и [контракт режимов](../backtests/pairs-minute/README.md#повтор-по-сохранённым-решениям-пары). Покажи первую строку `baseline/signals.parquet` с крайним режимом, найди в `baseline/minute-traces.npz` последующие изменения позиции по обеим ногам. В [исходнике трассы](../backtests/pairs-minute/reference/alpha_pairs_minute/frozen/src/pairs_minute/signal_kernel.py) столбец 0 — минута МСК, 5 и 6 — исполненные лоты, 11 и 12 — позиции в лотах. В этой модели лот CHMF равен одной акции, NLMK — десяти. Отдельные минуты одной заявки могут иметь одинаковый сигнал. Назови время сигнала и первых исполнений, затем итоговый marked PnL, комиссии и просадку в рублях.

### 4. Что изменит более широкий вход?

> Дальше. Входим при отклонении от 1,5σ. Оставь выход 0,7σ, историю, бюджет и исполнение прежними. Покажи изменение и отчёт варианта.

```sh
.venv/bin/python - "$D/wide.json" <<'PY'
import json, sys
from pathlib import Path
cfg = json.loads(Path("experiments/demo/n60-open-carry.json").read_text())
cfg["entry_sigma"] = 1.5
with open(sys.argv[1], "x") as f:
    json.dump(cfg, f, indent=2)
PY
.venv/bin/python scripts/af.py run pairs-minute-baseline --config "$D/wide.json" --output "$D/wide"
```

Сравни `wide/candidate.py` с исходным кандидатом. Меняется только значение по умолчанию для `c_in` в `entrypoint`. В `wide/walk-forward.json` проверь `windows[].selected_parameters` для всех окон. Покажи `wide/report.md`, остановись перед сравнением.

### 5. Как проверить результат и выбрать версию?

```sh
.venv/bin/python scripts/af.py replay-minute --run "$D/baseline" --output "$D/baseline-replay"
.venv/bin/python scripts/af.py replay-minute --run "$D/wide" --output "$D/wide-replay"
.venv/bin/python experiments/demo/compare_pair_sigma.py "$D"
```

Оба повтора должны вернуть `parity: exact`. [Сравнение](../experiments/demo/compare_pair_sigma.py) проверяет версии, данные, настройки и окна. Покажи таблицу из `comparison.json`: число открытий из полностью нулевой позиции, комиссии, просадка и marked PnL. Открытием здесь считаем первую исполненную ногу после того, как обе позиции были нулевыми. Это счётчик фактической экспозиции. Отдельно посчитаны минуты с исполнением по каждой ноге. Объясни, какие условия выбора выполнены. Использованный период уже участвовал в разработке стратегии.
