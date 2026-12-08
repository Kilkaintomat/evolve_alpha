"""Replace this factory, or set ALPHA_LLM_FACTORY=package.module:create_llm.

The custom factory receives model, temperature, max_tokens, request_timeout and writer;
it returns a LangChain Runnable supporting invoke, ainvoke and with_structured_output.
Credentials stay in environment/.env and never enter run_config.yaml or run_meta.json.
"""
from __future__ import annotations

import importlib
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.runnables import Runnable


def settings() -> dict:
    # The project file is authoritative even when tmux inherited an old key.
    load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=not bool(os.getenv("NABLA_PROMPT_TRACE")))
    factory = os.getenv("ALPHA_LLM_FACTORY", "").strip()
    key_env = os.getenv("ALPHA_LLM_API_KEY_ENV", "OPENAI_API_KEY")
    base_url = os.getenv("ALPHA_LLM_BASE_URL", "https://openrouter.ai/api/v1")
    transport = os.getenv("ALPHA_LLM_TRANSPORT", "").strip()
    if os.getenv("NABLA_PROMPT_TRACE"):
        if (factory or transport or base_url.rstrip("/") != os.environ["NABLA_APPROVED_BASE_URL"].rstrip("/")
                or key_env != os.environ["NABLA_APPROVED_KEY_ENV"]):
            raise ValueError("Effective provider settings differ from the approved prompt-trial route")
    if factory and transport:
        raise ValueError("Choose llm.factory or llm.transport, not both")
    return {"factory": factory, "transport": transport, "api_key_env": key_env, "base_url": base_url}


def custom_factory(path: str):
    module, sep, name = path.partition(":")
    if not sep:
        raise ValueError("llm.factory: use package.module:function")
    factory = getattr(importlib.import_module(module), name)
    if not callable(factory):
        raise ValueError(f"llm.factory: {path} is not callable")
    return factory


def check_access_config() -> dict:
    cfg = settings()
    if cfg["factory"] or cfg["transport"]:
        custom_factory(cfg["factory"] or cfg["transport"])
    elif not os.getenv(cfg["api_key_env"]):
        raise ValueError(f"LLM: set {cfg['api_key_env']} in .env or the environment")
    return cfg


class SingleModelAdapter(Runnable):
    """Give a custom chat client the model-provenance method expected by GigaEvo."""
    def __init__(self, client, model):
        for name in ("invoke", "ainvoke", "with_structured_output"):
            if not callable(getattr(client, name, None)):
                raise TypeError(f"Custom LLM must implement {name}")
        self.client, self.model = client, model

    def invoke(self, input, config=None, **kwargs):
        return self.client.invoke(input, config=config, **kwargs)

    async def ainvoke(self, input, config=None, **kwargs):
        return await self.client.ainvoke(input, config=config, **kwargs)

    def with_structured_output(self, schema, **kwargs):
        return self.client.with_structured_output(schema, **kwargs)

    def get_last_model(self):
        return self.model


def create_llm(model: str, temperature: float, max_tokens: int,
               request_timeout: float, writer=None):
    cfg = check_access_config()
    kwargs = dict(model=model, temperature=float(temperature), max_tokens=int(max_tokens),
                  request_timeout=float(request_timeout), writer=writer)
    if cfg["factory"]:
        client = custom_factory(cfg["factory"])(**kwargs)
        return client if isinstance(client, Runnable) and callable(getattr(client, "get_last_model", None)) else SingleModelAdapter(client, model)
    from gigaevo.llm.models import MultiModelRouter
    if cfg["transport"]:
        from alpha_runtime.llm_transport import TransportChat
        params = {k: v for k, v in kwargs.items() if k != "writer"}
        client = TransportChat(custom_factory(cfg["transport"])(**params), **params)
    else:
        from alpha_runtime.openai_transport import create_chat
        client = create_chat(model=model, temperature=float(temperature), max_tokens=int(max_tokens),
                             request_timeout=float(request_timeout), base_url=cfg["base_url"],
                             api_key_env=cfg["api_key_env"])
    return MultiModelRouter([client], [1.0], writer=writer)
