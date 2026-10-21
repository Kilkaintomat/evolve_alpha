# Заменяемый доступ к LLM

Вся точка подключения находится в **`src/alpha_runtime/llm.py`**. Эволюция вызывает
`create_llm`, а не содержит адрес или авторизацию провайдера в торговом коде.
Отдельная команда **`scripts/check_llm.py`** позволяет проверить доступ до длительного расчёта.

## Совместимый HTTP API

В `configs/run.yaml`: `llm.base_url`, `llm.api_key_env` и `evolution.model`.
Ключ положите в `.env` под указанным именем либо передайте окружением. Стандартный endpoint —
OpenRouter; для него нужен его ключ. Другой сервер, совместимый с chat-completions интерфейсом
клиента, задаётся через `base_url`. Код целевой оценки/движка менять не требуется.

```bash
cp .env.example .env
# заполнить ключ, при необходимости HTTPS_PROXY
.venv/bin/python scripts/check_llm.py
ALPHA_LLM_BASE_URL=https://your-api.example/v1 \
  .venv/bin/python scripts/check_llm.py --request --model your-model
```

Без `--request` проверяются настройки и импорт фабрики, без API-вызова. С `--request`
отправляется один короткий запрос; он проверяет связь, но не весь цикл структурированной мутации.
Для проверки фабрики с YAML используйте те же `ALPHA_LLM_*`, что соответствуют полям конфига.
Лончер экспортирует их автоматически. Скрипт не печатает ключ и тело ошибки удалённого API.

`.env` загружается поверх унаследованных переменных для предотвращения старого ключа в tmux.
Храните в нём секреты/прокси, а не `ALPHA_LLM_BASE_URL`/`ALPHA_LLM_FACTORY`, иначе значения
из `.env` также перекроют YAML. Секреты не должны попадать в конфиг и паспорт запуска.

## Особая серверная схема доступа

Укажите `llm.factory: my_runtime.server_llm:create_llm`. Модуль должен импортироваться
в окружении запуска (например, `src/my_runtime/server_llm.py`). Фабрика получает только
настройки модели, а авторизацию/маршрутизацию реализует самостоятельно:

```python
# src/my_runtime/server_llm.py
import os
from langchain_openai import ChatOpenAI


def create_llm(*, model, temperature, max_tokens, request_timeout, writer=None):
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=request_timeout,
        base_url=os.environ['SERVER_LLM_URL'],
        api_key=os.environ['SERVER_LLM_TOKEN'],
        # Здесь можно подключить необходимые серверу заголовки/HTTP-клиент.
    )
```

Это пример фабрики для совместимого endpoint. Если сервер использует другой транспорт,
верните свой LangChain chat model/Runnable с `invoke`, `ainvoke` и
`with_structured_output(schema)`. Поддержка структурированного ответа нужна мутациям;
простой callable «строка → строка» недостаточен. Возвращаемые сообщения должны иметь
`content`, а ошибки/таймауты должны доходить до движка, не маскироваться пустым ответом.
`writer` необязателен для адаптера; это объект учёта вызовов, не учётные данные.

При выбранной фабрике требование стандартного `OPENAI_API_KEY` снимается. Команда проверки
импортирует фабрику, а `--request` вызывает её. Для полноценной проверки запустите одну
эпоху с `configs/demo.yaml`, подключив модель и фабрику в его копии.

Не меняйте `src/gigaevo_core/config/llm/openrouter.yaml` ради каждого сервера: несмотря на
историческое имя, он теперь вызывает общую фабрику `alpha_runtime.llm.create_llm`.

Если фабрике нужны переменные, заданные только в оболочке, перечислите их имена
в `ALPHA_LLM_ENV_NAMES="SERVER_LLM_URL SERVER_LLM_TOKEN"` перед запуском. Лончер передаст
их в новую tmux-сессию вместе с ключом стандартного адаптера и HTTP(S)-прокси.
Содержимое `.env` адаптер читает непосредственно, перечисление для него не требуется.
