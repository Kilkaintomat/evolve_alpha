"""Повтор запроса, когда ответ модели не разобрался в схему.

Серия 2026-07-29: LineageStage падала с `pydantic ValidationError: Invalid JSON: EOF while
parsing a string` примерно раз на 590 вызовов. Ответ обрывался на середине строки при
max_tokens=12000, то есть до потолка не доходил: обрыв случайный, а не следствие лимита.
Повтор живёт в LangGraphAgent, через который идут все агенты движка.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "gigaevo_core"))

from gigaevo.llm.agents import base as agent_base  # noqa: E402


class _Schema(BaseModel):
    value: int


def _validation_error() -> ValidationError:
    """Настоящий ValidationError с тем же типом ошибки, что приходил из прогонов."""
    try:
        _Schema.model_validate_json('{"value": "оборван')
    except ValidationError as exc:
        return exc
    raise AssertionError("ожидался ValidationError")


class _FlakyLLM:
    """Модель, которая срывается заданное число раз, потом отвечает."""

    def __init__(self, failures: int, exc: Exception | None = None):
        self.failures = failures
        self.calls = 0
        self.exc = exc or _validation_error()

    async def ainvoke(self, messages):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.exc
        return {"ok": True, "messages": messages}


class _Agent(agent_base.LangGraphAgent):
    StateSchema = dict

    def build_prompt(self, state):
        return state

    def parse_response(self, state):
        return state

    async def arun(self, *args, **kwargs):
        return await self._ainvoke_with_retry(kwargs.get("messages", []))


def _agent(llm) -> _Agent:
    # _build_graph компилирует граф LangGraph; для проверки повтора он не нужен, а его
    # сборка тянет схему состояния, поэтому конструктор обходится напрямую.
    a = _Agent.__new__(_Agent)
    a.llm = llm
    return a


class TestParseRetry:
    def test_single_truncated_response_is_retried(self, monkeypatch):
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRY_DELAY", 0.0)
        llm = _FlakyLLM(failures=1)
        out = asyncio.run(_agent(llm)._ainvoke_with_retry(["m"]))
        assert out["ok"] is True
        assert llm.calls == 2

    def test_succeeds_on_the_last_allowed_attempt(self, monkeypatch):
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRY_DELAY", 0.0)
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRIES", 3)
        llm = _FlakyLLM(failures=2)
        assert asyncio.run(_agent(llm)._ainvoke_with_retry(["m"]))["ok"] is True
        assert llm.calls == 3

    def test_gives_up_and_reraises_after_the_last_attempt(self, monkeypatch):
        """Исчерпав попытки, стадия обязана упасть, а не вернуть выдуманный ответ."""
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRY_DELAY", 0.0)
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRIES", 3)
        llm = _FlakyLLM(failures=99)
        with pytest.raises(ValidationError):
            asyncio.run(_agent(llm)._ainvoke_with_retry(["m"]))
        assert llm.calls == 3

    def test_json_decode_error_is_retried_too(self, monkeypatch):
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRY_DELAY", 0.0)
        llm = _FlakyLLM(failures=1, exc=json.JSONDecodeError("EOF", "{", 1))
        assert asyncio.run(_agent(llm)._ainvoke_with_retry(["m"]))["ok"] is True
        assert llm.calls == 2

    def test_network_and_cancellation_are_not_retried(self, monkeypatch):
        """Сетевые отказы повторяет клиент OpenAI, отмена обязана дойти до вызывающего."""
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRY_DELAY", 0.0)
        for exc in (ConnectionError("сеть"), asyncio.CancelledError()):
            llm = _FlakyLLM(failures=99, exc=exc)
            with pytest.raises(type(exc)):
                asyncio.run(_agent(llm)._ainvoke_with_retry(["m"]))
            assert llm.calls == 1

    def test_healthy_call_is_not_repeated(self, monkeypatch):
        llm = _FlakyLLM(failures=0)
        asyncio.run(_agent(llm)._ainvoke_with_retry(["m"]))
        assert llm.calls == 1

    def test_acall_llm_goes_through_the_retry(self):
        """Повтор обязан стоять на общем пути, иначе агенты обойдут его стороной."""
        src = (ROOT / "src" / "gigaevo_core" / "gigaevo" / "llm" / "agents"
               / "base.py").read_text()
        assert "self._ainvoke_with_retry(state[\"messages\"])" in src
        assert "await self.llm.ainvoke(state[\"messages\"])" not in src

    def test_retry_count_is_configurable(self, monkeypatch):
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRY_DELAY", 0.0)
        monkeypatch.setattr(agent_base, "LLM_PARSE_RETRIES", 5)
        llm = _FlakyLLM(failures=4)
        assert asyncio.run(_agent(llm)._ainvoke_with_retry(["m"]))["ok"] is True
        assert llm.calls == 5
