"""Copy this module for a private API; change payload(), headers() and decode().

The supplied implementation speaks chat-completions JSON over HTTP. Connections
are pooled for the lifetime of the transport. Async requests never block the loop.
Credentials are read only here and never included in the normalized request.
"""
from __future__ import annotations

import json
import os

import httpx


class ServerTransport:
    def __init__(self):
        self.url = os.environ["SERVER_LLM_URL"]
        self.sync = httpx.Client()
        self.async_client = httpx.AsyncClient()

    def headers(self):
        token = os.getenv("SERVER_LLM_TOKEN", "")
        return {"Authorization": f"Bearer {token}"} if token else {}

    def payload(self, request):
        messages = list(request["messages"])
        schema = request["response_schema"]
        if schema is not None:
            # Works with APIs without native function/tool calling. A private API
            # can replace this with its own constrained-decoding/schema parameter.
            messages = [{"role": "system", "content": "Return only valid JSON matching this schema, without Markdown: "
                         + json.dumps(schema, ensure_ascii=False)}, *messages]
        return {k: request[k] for k in ("model", "temperature", "max_tokens")} | {"messages": messages}

    def decode(self, response):
        response.raise_for_status()
        data = response.json()
        choice = data["choices"][0]
        return dict(content=choice["message"]["content"], model=data.get("model"),
                    finish_reason=choice.get("finish_reason"), usage=data.get("usage", {}))

    def complete(self, request):
        return self.decode(self.sync.post(self.url, headers=self.headers(),
                          json=self.payload(request), timeout=request["timeout"]))

    async def acomplete(self, request):
        response = await self.async_client.post(self.url, headers=self.headers(),
                         json=self.payload(request), timeout=request["timeout"])
        return self.decode(response)

    def close(self):
        self.sync.close()

    async def aclose(self):
        await self.async_client.aclose()


def create_transport(**settings):
    return ServerTransport()
