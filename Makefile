# All commands run from the repository root. Override PY for an existing Python 3.12 env.
PY ?= .venv/bin/python
TORCH_BACKEND ?= cpu
CONFIG ?= configs/run.yaml
export PYTHONPATH := src:src/gigaevo_core:scripts
export MPLCONFIGDIR := $(CURDIR)/.cache/matplotlib
export XDG_CACHE_HOME := $(CURDIR)/.cache
export PYTHONDONTWRITEBYTECODE := 1
.DEFAULT_GOAL := help
.PHONY: help install install-embeddings hourly-demo env env-evolution prepare-data demo smoke preflight run stop plots report test test-fast test-file lint

help: ## показать команды
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-16s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
install: ## установить CPU-окружение Python 3.12 (нужен uv)
	uv venv .venv --python 3.12
	uv pip install --python .venv/bin/python --no-deps -r requirements.runtime.lock.txt
install-embeddings: ## отдельно установить локальные embedding/RAG зависимости; по умолчанию CPU
	$(PY) scripts/install_embeddings.py --python $(PY) --torch-backend $(TORCH_BACKEND)
env: ## проверить Python и импорты без LLM и внешних сервисов
	$(PY) scripts/check_environment.py
env-evolution: ## дополнительно проверить Redis и настройки доступа к LLM
	$(PY) scripts/check_environment.py --evolution
prepare-data: ## подготовить согласованную панель из поставляемых данных, без сети
	$(PY) scripts/prepare_data.py
demo: ## короткий бэктест трёх сидов на синтетических данных, без LLM и Redis
	$(PY) scripts/make_demo_data.py
	$(PY) scripts/run_demo.py --config configs/demo.yaml
hourly-demo: ## короткий пример на поставляемых часовых данных и NHF, без LLM
	$(PY) scripts/run_demo.py --config configs/hourly_demo.yaml --out experiments/hourly_demo
preflight: ## проверить конфиг, данные и причинность всех выбранных сидов
	$(PY) scripts/preflight.py --config $(CONFIG)
smoke: ## те же сиды плюс полный расчёт оценки (448 сидов — длительная проверка)
	$(PY) scripts/smoke_eval.py --config $(CONFIG)
run: ## запустить эволюцию: make run NAME=1001 CONFIG=configs/run.yaml
	@test -n "$(NAME)" || { echo 'Нужен NAME=<свободный номер>'; exit 2; }
	ALPHA_PYTHON=$(PY) bash scripts/run_alpha.sh --config $(CONFIG) --name $(NAME)
stop: ## штатно остановить и сохранить прогон: make stop NAME=1001
	@test -n "$(NAME)" || { echo 'Нужен NAME=<номер>'; exit 2; }
	bash scripts/stop_alpha.sh --name $(NAME)
plots: ## обновить графики: make plots EXP=1001 FORCE=1 (FORCE необязателен)
	@test -n "$(EXP)" || { echo 'Нужен EXP=<номер>'; exit 2; }
	$(PY) scripts/refresh_plots.py --exp $(EXP) $(if $(FORCE),--force,)
report: ## обновить отчёт из готовых артефактов: make report EXP=1001
	@test -n "$(EXP)" || { echo 'Нужен EXP=<номер>'; exit 2; }
	$(PY) scripts/report_run.py --exp $(EXP)
test: ## тесты
	$(PY) -m pytest tests/ -q
test-fast: ## остановиться на первом упавшем тесте
	$(PY) -m pytest tests/ -q -x
test-file: ## один файл: make test-file FILE=tests/test_handover_readiness.py
	$(PY) -m pytest $(FILE) -q
lint: ## проверить синтаксис без записи bytecode
	$(PY) -c 'import ast,pathlib; paths=[p for root in ("scripts","src","tests") for p in pathlib.Path(root).rglob("*.py")]; [ast.parse(p.read_text(),filename=str(p)) for p in paths]; print("Python syntax OK")'
	@for f in scripts/*.sh; do bash -n "$$f" || exit 1; done
