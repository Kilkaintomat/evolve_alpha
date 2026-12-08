"""Default provider construction, isolated from routing and trading code."""
import os


def create_chat(*, model, temperature, max_tokens, request_timeout, base_url, api_key_env):
    from langchain_openai import ChatOpenAI
    trace_options = {}
    if os.environ.get("NABLA_PROMPT_TRACE"):
        from alpha_runtime.prompt_trace import clients
        trace_options = clients()
        from alpha_runtime import prompt_budget
        if prompt_budget.enabled():
            trace_options.update(extra_body=prompt_budget.provider_options(), reasoning_effort="low")
    return ChatOpenAI(**trace_options, model=model, temperature=temperature, max_tokens=max_tokens,
                      timeout=request_timeout, base_url=base_url,
                      api_key=os.environ[api_key_env])
