"""Record provider billing before parsing model output, including failed parses.

The journal contains identifiers and usage only: no prompts, completions or keys.
HTTP hooks cover every SDK retry and both synchronous and asynchronous clients.
"""
from __future__ import annotations

from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import uuid

from langchain_openai import ChatOpenAI

PRICES = {
    'google/gemini-3.1-flash-lite': {'input': .25, 'output': 1.5, 'cached_input': .025},
    'google/gemini-3-flash-preview': {'input': .5, 'output': 3., 'cached_input': .05},
}


def append_event(path, event):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {'at_utc': datetime.now(timezone.utc).isoformat(), **event}
    with path.open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.write(json.dumps(event, allow_nan=False) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def record_request(path, request):
    if not request.url.path.endswith('/chat/completions'):
        return
    payload = json.loads(request.content)
    if payload.get('stream'):
        raise ValueError('Billing journal currently requires non-streaming completions')
    request_id = str(uuid.uuid4())
    request.extensions['alpha_cost_request_id'] = request_id
    append_event(path, {'kind': 'request', 'request_id': request_id,
                        'model': payload['model'], 'max_tokens': payload.get('max_tokens',
                        payload.get('max_completion_tokens'))})


def record_response(path, response):
    request_id = response.request.extensions.get('alpha_cost_request_id')
    if request_id is None:
        return
    try:
        body = response.json()
    except (ValueError, UnicodeError):
        body = {}
    append_event(path, {'kind': 'response', 'request_id': request_id,
                        'http_status': response.status_code, 'generation_id': body.get('id'),
                        'model': body.get('model'), 'usage': body.get('usage'),
                        'finish_reasons': [c.get('finish_reason') for c in body.get('choices') or []]})


class AccountedChatOpenAI(ChatOpenAI):
    """Keep core model routing intact and attach accounting to proxied clients."""

    def __init__(self, *, ledger_path=None, **kwargs):
        super().__init__(**kwargs)
        path = ledger_path or os.environ['ALPHA_LLM_COST_LEDGER']
        # With OPENAI_PROXY, LangChain exposes both explicit HTTPX clients.
        if self.http_client is None or self.http_async_client is None:
            raise ValueError('Cost accounting requires explicit proxied HTTP clients')

        def on_request(request):
            record_request(path, request)

        def on_response(response):
            response.read()
            record_response(path, response)

        async def on_async_request(request):
            record_request(path, request)

        async def on_async_response(response):
            await response.aread()
            record_response(path, response)

        self.http_client.event_hooks.setdefault('request', []).append(on_request)
        self.http_client.event_hooks.setdefault('response', []).append(on_response)
        self.http_async_client.event_hooks.setdefault('request', []).append(on_async_request)
        self.http_async_client.event_hooks.setdefault('response', []).append(on_async_response)


def summarize(path):
    requests, responses, generations = {}, {}, {}
    path = Path(path)
    if path.exists():
        with path.open() as stream:
            fcntl.flock(stream, fcntl.LOCK_SH)
            for line in stream:
                event = json.loads(line)
                if event['kind'] == 'request':
                    requests[event['request_id']] = event
                elif event['kind'] == 'response':
                    responses[event['request_id']] = event
                    if event.get('generation_id'):
                        generations[event['generation_id']] = event
    cost = 0.
    tokens = {'prompt': 0, 'completion': 0, 'reasoning': 0}
    missing_cost = 0
    by_model = {}
    for event in generations.values():
        usage = event.get('usage') or {}
        model = event.get('model') or requests.get(event['request_id'], {}).get('model', 'unknown')
        item = by_model.setdefault(model, {'responses': 0, 'billed_usd': 0.})
        item['responses'] += 1
        for target, source in [('prompt', 'prompt_tokens'), ('completion', 'completion_tokens')]:
            tokens[target] += usage.get(source, 0) or 0
        # Reasoning is a subset of completion, never added to cost a second time.
        tokens['reasoning'] += (usage.get('completion_tokens_details') or {}).get('reasoning_tokens', 0) or 0
        if usage.get('cost') is None:
            missing_cost += 1
        else:
            cost += float(usage['cost'])
            item['billed_usd'] += float(usage['cost'])
    unpriced_successes = sum(1 for e in responses.values()
                            if 200 <= e['http_status'] < 300 and not e.get('generation_id'))
    unresolved = len(requests.keys() - responses.keys())
    return {'updated_at_utc': datetime.now(timezone.utc).isoformat(),
            'billed_usd_known': cost, 'requests': len(requests),
            'generations': len(generations), 'tokens': tokens, 'by_model': by_model,
            'responses_without_cost': missing_cost + unpriced_successes,
            'requests_without_response': unresolved,
            'http_errors': sum(e['http_status'] >= 400 for e in responses.values()),
            'billing_complete': missing_cost + unpriced_successes + unresolved == 0,
            'price_reference_usd_per_million': PRICES,
            'cost_basis': 'OpenRouter usage.cost; excludes credit purchase fees and server rental'}


def write_summary(ledger, output, *, finished=False):
    report = summarize(ledger)
    report['run_finished'] = finished
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix('.tmp')
    temp.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    temp.replace(output)
    return report
