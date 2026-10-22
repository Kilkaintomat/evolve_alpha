"""Bridge a plain dict transport to the unchanged engine's chat interface.

The server integration implements complete(request) and async acomplete(request).
No LangChain objects, prompt parsing or engine imports are needed in that module.
"""
from __future__ import annotations

import inspect

from langchain_core.messages import AIMessage, convert_to_messages
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel


class TransportChat(Runnable):
    def __init__(self, transport, *, model, temperature, max_tokens, request_timeout):
        for method in ("complete", "acomplete"):
            if not callable(getattr(transport, method, None)):
                raise TypeError(f"LLM transport must implement {method}")
        if not inspect.iscoroutinefunction(transport.acomplete):
            raise TypeError("LLM transport acomplete must be async")
        self.transport = transport
        self.model_name = model
        self.parameters = dict(model=model, temperature=temperature,
                               max_tokens=max_tokens, timeout=request_timeout)

    def request(self, value, schema=None):
        if hasattr(value, "to_messages"):
            value = value.to_messages()
        messages = convert_to_messages([("human", value)] if isinstance(value, str) else value)
        roles = {"human": "user", "ai": "assistant", "system": "system"}
        wire = []
        for message in messages:
            if message.type not in roles or not isinstance(message.content, str):
                raise TypeError("LLM transport supports text system/user/assistant messages")
            wire.append(dict(role=roles[message.type], content=message.content))
        return {**self.parameters, "messages": wire, "response_schema": schema}

    @staticmethod
    def response(result):
        if not isinstance(result, dict) or not isinstance(result.get("content"), str) or not result["content"].strip():
            raise ValueError("LLM transport response requires nonempty string content")
        if result.get("finish_reason") in ("length", "max_tokens", "content_filter"):
            raise ValueError("LLM response is incomplete or filtered")
        return AIMessage(content=result["content"], response_metadata={
            "model_name": result.get("model"), "finish_reason": result.get("finish_reason"),
            "token_usage": result.get("usage", {}),
        })

    def invoke(self, input, config=None, **kwargs):
        return self.response(self.transport.complete(self.request(input)))

    async def ainvoke(self, input, config=None, **kwargs):
        return self.response(await self.transport.acomplete(self.request(input)))

    def with_structured_output(self, schema, *, include_raw=False, **kwargs):
        if not isinstance(schema, type) or not issubclass(schema, BaseModel):
            raise TypeError("Structured output requires a Pydantic model class")
        # Construct once per agent, not once per request. No shared mutable buffers.
        wire_schema = schema.model_json_schema()

        def parse(result):
            raw = self.response(result)
            # Strict JSON/Pydantic validation. Do not hide refusal/truncation as code.
            parsed = schema.model_validate_json(raw.content)
            return {"raw": raw, "parsed": parsed, "parsing_error": None} if include_raw else parsed

        def call(value):
            return parse(self.transport.complete(self.request(value, wire_schema)))

        async def acall(value):
            return parse(await self.transport.acomplete(self.request(value, wire_schema)))

        return RunnableLambda(call, afunc=acall)
