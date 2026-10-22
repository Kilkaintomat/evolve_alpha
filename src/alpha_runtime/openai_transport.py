"""Default provider construction, isolated from routing and trading code."""
import os


def create_chat(*, model, temperature, max_tokens, request_timeout, base_url, api_key_env):
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=model, temperature=temperature, max_tokens=max_tokens,
                      timeout=request_timeout, base_url=base_url,
                      api_key=os.environ[api_key_env])
