# Частые команды проекта. Полный список: make help
#
# Все цели рассчитаны на окружение репозитория: интерпретатор .venv/bin/python и
# PYTHONPATH=src. Длительные вещи (прогон эволюции) запускаются через scripts/run_alpha.sh,
# который сам создаёт сессию tmux, поэтому make их не блокирует.

PY := .venv/bin/python
PYTEST := PYTHONPATH=src $(PY) -m pytest

.DEFAULT_GOAL := help
.PHONY: help env test test-fast test-file lint smoke run stop panel audit-fitness clean

help: ## показать список целей
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

env: ## проверить окружение: интерпретатор, зависимости, ключ, панель
	@$(PY) --version
	@PYTHONPATH=src $(PY) -c "import gigaevo, pandas, redis; print('зависимости на месте')"
	@$(PY) -c "import sys, numpy, pandas; \
		ok = numpy.__version__ == '2.5.1' and pandas.__version__ == '2.2.2'; \
		print(('версии для побитового повторения: numpy %s, pandas %s' % (numpy.__version__, pandas.__version__)) \
			if ok else ('ВНИМАНИЕ: numpy %s / pandas %s, эталон считался на 2.5.1 / 2.2.2, побитовое совпадение не гарантируется' % (numpy.__version__, pandas.__version__)))"
	@$(PY) -c "\
	import importlib.util as u; \
	bad = [m for m in ('bottleneck', 'numexpr') if u.find_spec(m)]; \
	print('ВНИМАНИЕ: установлены %s, pandas считает через них и числа уплывают в последнем бите; удалить: .venv/bin/pip uninstall -y %s' % (', '.join(bad), ' '.join(bad)) if bad else 'bottleneck/numexpr отсутствуют (так и нужно)')"
	@grep -qE '^OPENAI_API_KEY=.+' .env 2>/dev/null && echo ".env: ключ OpenRouter найден" || echo ".env: ключа нет или он пустой (образец: .env.example)"
	@rs="$(CURDIR)/../evolve_strategies/gigaevo_env/bin/redis-server"; \
		[ -x "$$rs" ] || rs="$${ALPHA_REDIS_SERVER:-}"; \
		[ -n "$$rs" ] && [ -x "$$rs" ] || rs="$$(command -v redis-server 2>/dev/null || true)"; \
		[ -n "$$rs" ] && echo "redis-server: $$rs" \
			|| echo "redis-server нет: ни ../evolve_strategies/gigaevo_env/bin/redis-server, ни ALPHA_REDIS_SERVER, ни в PATH; поставить любым способом (пакетный менеджер или conda)"
	@tm="$$(command -v tmux 2>/dev/null || true)"; \
		[ -n "$$tm" ] || { [ -x "$$HOME/miniforge3/bin/tmux" ] && tm="$$HOME/miniforge3/bin/tmux"; }; \
		[ -n "$$tm" ] && echo "tmux: $$tm" || echo "tmux нет ни в PATH, ни в ~/miniforge3/bin/tmux; без него run_alpha.sh не запустится"
	@missing=""; for f in train val test; do \
		[ -f data/panel_iss_last/$$f.parquet ] || missing="$$missing $$f.parquet"; done; \
		[ -z "$$missing" ] && echo "панель data/panel_iss_last на месте" \
			|| echo "панели data/panel_iss_last нет (не хватает:$$missing), сборка: docs/RUNBOOK.md, раздел «Данные»"

test: ## весь набор тестов
	$(PYTEST) tests/ -q

test-fast: ## тесты до первого падения, начиная с упавших в прошлый раз
	$(PYTEST) tests/ -q -x --last-failed --last-failed-no-failures all

test-file: ## один файл: make test-file FILE=tests/test_tz_sim.py
	$(PYTEST) $(FILE) -q

lint: ## синтаксис python-модулей и shell-скриптов
	$(PY) -m compileall -q src/alpha_factors src/foundation src/factor_research \
		src/factor_portfolio scripts
	@for f in scripts/*.sh; do bash -n "$$f" || exit 1; done
	@echo "синтаксис в порядке"

smoke: ## прогон исходных альфа-факторов через фитнес без обращений к LLM
	PYTHONPATH=src $(PY) scripts/smoke_eval.py

run: ## запустить прогон (диалог спросит параметры): make run
	scripts/run_alpha.sh

stop: ## остановить прогон: make stop NAME=exp21
	scripts/stop_alpha.sh --name $(NAME)

panel: ## собрать панель из исходных данных
	PYTHONPATH=src $(PY) scripts/fetch_ohlcv.py
	PYTHONPATH=src $(PY) scripts/fetch_market_indices.py
	PYTHONPATH=src $(PY) scripts/build_panel.py

audit-fitness: ## замеры по книге и окнам walk-forward на архиве exp_20
	PYTHONPATH=src $(PY) scripts/audit_wf_vs_continuous.py 8
	PYTHONPATH=src $(PY) scripts/audit_walkforward.py 12
	PYTHONPATH=src $(PY) scripts/audit_wf_geometry.py 15

clean: ## удалить кэши python и pytest
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -rf .pytest_cache
