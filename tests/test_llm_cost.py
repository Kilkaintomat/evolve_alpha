"""Billing must include retries/invalid structured output without leaking text."""
import asyncio
import json

import httpx
import pytest
from pydantic import BaseModel

from alpha_pipeline.llm_cost import AccountedChatOpenAI, append_event, summarize


def model(tmp_path, handler):
    transport = httpx.MockTransport(handler)
    return AccountedChatOpenAI(
        ledger_path=tmp_path/'usage.jsonl', model='google/gemini-3-flash-preview',
        api_key='test-only', base_url='https://openrouter.ai/api/v1', openai_proxy='',
        http_client=httpx.Client(transport=transport),
        http_async_client=httpx.AsyncClient(transport=transport), max_retries=0,
    )


def payload(generation='gen-test', content='OK'):
    return {'id': generation, 'object': 'chat.completion', 'created': 1,
            'model': 'google/gemini-3-flash-preview',
            'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': content},
                         'finish_reason': 'stop'}],
            'usage': {'prompt_tokens': 100, 'completion_tokens': 30, 'total_tokens': 130,
                      'completion_tokens_details': {'reasoning_tokens': 20}, 'cost': .00014}}


@pytest.mark.parametrize('asynchronous', [False, True])
def test_provider_cost_is_recorded_without_prompt_or_completion(tmp_path, asynchronous):
    m = model(tmp_path, lambda r: httpx.Response(200, json=payload(content='private reply')))
    if asynchronous:
        asyncio.run(m.ainvoke('private prompt'))
    else:
        m.invoke('private prompt')
    report = summarize(tmp_path/'usage.jsonl')
    assert report['billed_usd_known'] == .00014
    assert report['tokens'] == {'prompt': 100, 'completion': 30, 'reasoning': 20}
    assert report['billing_complete']
    assert 'private' not in (tmp_path/'usage.jsonl').read_text()


def test_cost_survives_structured_output_parse_failure(tmp_path):
    class Answer(BaseModel):
        number: int
    m = model(tmp_path, lambda r: httpx.Response(200, json=payload(content='{"number":')))
    with pytest.raises(Exception):
        m.with_structured_output(Answer, method='json_schema').invoke('Return number')
    assert summarize(tmp_path/'usage.jsonl')['billed_usd_known'] == .00014


def test_missing_cost_and_unanswered_requests_are_never_reported_as_exact(tmp_path):
    m = model(tmp_path, lambda r: httpx.Response(200, json={**payload(), 'usage': {}}))
    m.invoke('hello')
    append_event(tmp_path/'usage.jsonl', {'kind': 'request', 'request_id': 'lost'})
    report = summarize(tmp_path/'usage.jsonl')
    assert report['responses_without_cost'] == 1
    assert report['requests_without_response'] == 1
    assert not report['billing_complete']


def test_duplicate_generation_is_counted_once(tmp_path):
    m = model(tmp_path, lambda r: httpx.Response(200, json=payload()))
    m.invoke('hello')
    m.invoke('hello again')
    report = summarize(tmp_path/'usage.jsonl')
    assert report['requests'] == 2
    assert report['generations'] == 1
    assert report['billed_usd_known'] == .00014
