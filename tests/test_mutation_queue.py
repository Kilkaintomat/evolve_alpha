"""Real disk journal and engine boundary, with no paid/network LLM calls."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from openai import APIStatusError

from alpha_pipeline.mutation_queue import MutationQueue, ResponseFormatError
from alpha_pipeline.reliable_mutation import (
    ReliableEvolutionEngine, freeze_job, invoke_frozen, model_settings, persist_job,
    single_attempt_operator,
)
from gigaevo.evolution.mutation.base import MutationSpec
from gigaevo.evolution.mutation.role_operator import RoleAwareLLMMutationOperator
from gigaevo.llm.agents.mutation import MutationAgent, MutationStructuredOutput
from gigaevo.llm.models import MultiModelRouter
from gigaevo.programs.program import Program
from langchain_openai import ChatOpenAI


@pytest.fixture
def queue(tmp_path):
    q = MutationQueue(tmp_path/'generation.sqlite3', {'run': 'test'}, base_delay=0)
    yield q
    q.close()


def job(q, payload=None):
    jid = q.enqueue(payload or {'parents': ['parent1'], 'messages': ['exact prompt']})
    assert q.claim() == jid
    return jid


def api_error(code):
    response = httpx.Response(code, request=httpx.Request('POST', 'https://example.invalid'))
    return APIStatusError('not logged', response=response, body=None)


@pytest.mark.parametrize('error', [TimeoutError(), httpx.ConnectError('offline'),
                                  api_error(429), api_error(503),
                                  json.JSONDecodeError('bad', '', 0), ResponseFormatError()])
def test_retry_exact_payload_and_separate_failure_counts(queue, error):
    jid = job(queue)
    calls = []

    async def invoke(payload):
        calls.append(payload)
        assert queue.get(jid)['payload'] == payload  # saved before HTTP
        if len(calls) == 1:
            raise error
        return {'code': 'def entrypoint(panel): return panel'}

    out = asyncio.run(queue.generate(jid, invoke))
    assert out['code'].startswith('def ')
    assert calls[0] == calls[1]
    assert queue.get(jid)['attempts'] == 2
    assert queue.summary()['events']['request_attempt'] == 2
    assert queue.summary()['events'].get('transport', 0)+queue.summary()['events'].get('response_format', 0) == 1
    assert queue.claim() is None  # ready response is still owned by this coroutine


def test_permanent_api_failure_not_retried(queue):
    jid = job(queue)
    async def invoke(payload):
        raise api_error(401)
    assert asyncio.run(queue.generate(jid, invoke)) is None
    assert queue.get(jid)['attempts'] == 1
    assert queue.get(jid)['error_kind'] == 'permanent_api'


def test_retry_limit_survives_reopen(tmp_path):
    path = tmp_path/'journal.sqlite3'
    q = MutationQueue(path, {}, max_attempts=2, base_delay=0)
    jid = job(q)
    async def interrupt(payload):
        raise asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(q.generate(jid, interrupt))
    q.close()  # emulate restart: running -> pending, attempts not reset
    q = MutationQueue(path, {}, max_attempts=99, base_delay=0)
    try:
        assert q.claim() == jid
        async def fail(payload):
            raise TimeoutError()
        assert asyncio.run(q.generate(jid, fail)) is None
        assert q.get(jid)['attempts'] == 2
        assert q.get(jid)['state'] == 'failed'
    finally:
        q.close()


def test_ready_response_survives_restart_without_new_llm_call(tmp_path):
    path = tmp_path/'journal.sqlite3'
    q = MutationQueue(path, {}, base_delay=0)
    jid = job(q)
    async def succeed(payload):
        return {'code': 'saved'}
    asyncio.run(q.generate(jid, succeed))
    q.close()
    q = MutationQueue(path, {})
    try:
        assert q.claim() == jid
        async def forbidden(payload):
            pytest.fail('saved answer must not trigger another LLM request')
        assert asyncio.run(q.generate(jid, forbidden)) == {'code': 'saved'}
    finally:
        q.close()


def test_expired_job_and_retry_after_do_not_loop(queue):
    jid = job(queue)
    with queue.db:
        queue.db.execute('UPDATE jobs SET deadline=0 WHERE id=?', (jid,))
    async def forbidden(payload):
        pytest.fail('expired')
    assert asyncio.run(queue.generate(jid, forbidden)) is None
    assert queue.get(jid)['attempts'] == 0
    jid2 = job(queue)
    async def throttled(payload):
        err = api_error(429)
        err.response.headers['retry-after'] = '3600'
        raise err
    assert asyncio.run(queue.generate(jid2, throttled)) is None
    assert queue.get(jid2)['error_kind'] == 'retry_deadline'
    assert queue.get(jid2)['attempts'] == 1


def test_disk_owner_and_binding(tmp_path):
    path = tmp_path/'journal.sqlite3'
    q = MutationQueue(path, {'model': 'a'})
    try:
        with pytest.raises(RuntimeError, match='Another engine'):
            MutationQueue(path, {'model': 'a'})
        assert path.stat().st_mode & 0o777 == 0o600
    finally:
        q.close()
    with pytest.raises(ValueError, match='different'):
        MutationQueue(path, {'model': 'b'})
    q = MutationQueue(path, {'model': 'a'})
    q.close()


def test_concurrent_jobs_keep_separate_prompts(queue):
    ids = [queue.enqueue({'prompt': str(i)}) for i in range(12)]
    async def exercise():
        async def one():
            jid = queue.claim()
            async def invoke(payload):
                await asyncio.sleep(.001)
                return {'echo': payload['prompt']}
            try:
                return jid, await queue.generate(jid, invoke)
            finally:
                queue.release(jid)
        return await asyncio.gather(*(one() for _ in ids))
    results = dict(asyncio.run(exercise()))
    assert len(results) == len(ids)
    for i, jid in enumerate(ids):
        assert results[jid] == {'echo': str(i)}


def make_operator(monkeypatch):
    monkeypatch.setattr(MultiModelRouter, '_verify_models', lambda self: None)
    model = ChatOpenAI(model='test-model', api_key='unused-test-key', max_retries=2)
    router = MultiModelRouter([model], [1.])
    op = object.__new__(RoleAwareLLMMutationOperator)
    op.llm_wrapper, op.mutation_mode = router, 'rewrite'
    op.strip_comments_and_docstrings = False
    op.agent = MutationAgent(router, 'system', '{parent_blocks}')
    return op


def test_only_generation_sdk_retries_disabled(monkeypatch):
    original = make_operator(monkeypatch)
    cloned = single_attempt_operator(original)
    assert original.llm_wrapper.models[0].root_async_client.max_retries == 2
    assert cloned.llm_wrapper.models[0].root_async_client.max_retries == 0
    assert cloned.llm_wrapper.models[0].root_client.max_retries == 0
    assert cloned.agent is not original.agent
    assert model_settings(cloned.llm_wrapper)['max_retries'] == 0
    assert 'api_key' not in json.dumps(model_settings(cloned.llm_wrapper))


def test_real_parser_retries_json_but_leaves_python_validation_to_backtest(queue, monkeypatch):
    op = make_operator(monkeypatch)
    parent = Program(code='def entrypoint(panel): return panel')
    payload = freeze_job(op, [parent], 7, {'model_name': 'test-model'})
    jid = job(queue, payload)
    calls = []
    async def invoke(messages):
        calls.append(messages)
        if len(calls) == 1:
            raise json.JSONDecodeError('truncated', '', 0)
        return MutationStructuredOutput(archetype='test', justification='test', code='def invalid_python(:')
    op.agent.structured_llm = SimpleNamespace(ainvoke=invoke)
    out = asyncio.run(queue.generate(jid, lambda p: invoke_frozen(op, p)))
    spec = MutationSpec.model_validate(out)
    assert spec.code == 'def invalid_python(:'
    assert spec.parents[0].id == parent.id
    assert spec.metadata['parent_roles']['exploit'] == parent.id
    assert calls[0] == calls[1]
    assert queue.get(jid)['attempts'] == 2


def test_redis_ack_lost_does_not_duplicate_or_orphan(queue):
    parent = Program(code='parent')
    payload = {'iteration': 8}
    jid = job(queue, payload)
    response = json.loads(MutationSpec(code='child', parents=[parent], name='test').model_dump_json())
    saved, counts = {}, []
    async def get(key):
        return saved.get(key)
    async def add(program):
        saved[program.id] = program
        raise ConnectionError('Redis wrote, acknowledgement lost')
    engine = SimpleNamespace(storage=SimpleNamespace(get=get, add=add),
                             metrics=SimpleNamespace(record_mutation_metrics=lambda *x: counts.append(x)))
    async def exercise():
        with pytest.raises(ConnectionError):
            await persist_job(engine, queue, jid, response)
        assert await persist_job(engine, queue, jid, response) == [jid]
        engine._in_flight = {jid}
        assert await persist_job(engine, queue, jid, response) == []
    asyncio.run(exercise())
    assert len(saved) == 1
    assert saved[jid].get_metadata('iteration') == 8
    assert counts == [(1, 0)]


def test_initial_redis_program_is_not_counted_again(queue):
    jid = job(queue)
    saved = Program(code='saved', id=jid)
    saved.set_metadata('generation_job_id', jid)
    async def get(key):
        return saved
    engine = SimpleNamespace(storage=SimpleNamespace(get=get), _initial_program_ids={jid})
    assert asyncio.run(persist_job(engine, queue, jid, {})) == []


def test_launcher_enables_queue_only_for_fast_observed_runs():
    source = (Path(__file__).parents[1]/'scripts/run_alpha.sh').read_text()
    start = source.index('if [ "${ALPHA_LOCAL_CONTEXT:-0}" = 1 ]; then', source.index('RUN_ARGV=('))
    block = source[start:source.index('# Набор порогов', start)]
    assert 'ALPHA_ROBUST_PROTOCOL' in block and 'ALPHA_OBSERVE_EPOCHS' in block
    assert 'ReliableEvolutionEngine' in block
    assert 'ALPHA_MUTATION_JOURNAL="$RUNTIME/mutations.sqlite3"' in block
    assert 'llm.models.0.max_retries=0' not in block


def test_real_http_client_503_bad_json_success_is_three_requests(queue, monkeypatch, tmp_path):
    """Exercise SDK, structured router/parser, journal and unchanged mutation operator."""
    from alpha_pipeline.llm_cost import AccountedChatOpenAI, summarize
    monkeypatch.setattr(MultiModelRouter, '_verify_models', lambda self: None)
    requests = []
    ledger = tmp_path/'cost.jsonl'
    async def handler(request):
        requests.append(json.loads(request.content))
        if len(requests) == 1:
            return httpx.Response(503, json={'error': {'message': 'temporary'}})
        content = '{broken' if len(requests) == 2 else json.dumps({
            'archetype': 'test', 'justification': 'test',
            'code': 'def entrypoint(panel): return panel', 'changes': [], 'insights_used': [],
        })
        return httpx.Response(200, json={
            'id': f'chatcmpl-test-{len(requests)}', 'object': 'chat.completion', 'created': 1, 'model': 'gpt-4o',
            'choices': [{'index': 0, 'finish_reason': 'stop',
                         'message': {'role': 'assistant', 'content': content}}],
            'usage': {'prompt_tokens': 1, 'completion_tokens': 1, 'total_tokens': 2, 'cost': .01},
        })
    async def exercise(sync_client):
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            model = AccountedChatOpenAI(model='gpt-4o', api_key='unused-test-key', max_retries=2,
                                       http_async_client=client, http_client=sync_client,
                                       ledger_path=ledger)
            router = MultiModelRouter([model], [1.])
            op = object.__new__(RoleAwareLLMMutationOperator)
            op.llm_wrapper, op.mutation_mode = router, 'rewrite'
            op.strip_comments_and_docstrings = False
            op.agent = MutationAgent(router, 'system', '{parent_blocks}')
            op = single_attempt_operator(op)
            payload = freeze_job(op, [Program(code='pass')], 0, model_settings(op.llm_wrapper))
            jid = job(queue, payload)
            response = await queue.generate(jid, lambda p: invoke_frozen(op, p))
            assert response['code'].startswith('def entrypoint')
            assert queue.get(jid)['attempts'] == 3
    with httpx.Client() as sync_client:
        asyncio.run(exercise(sync_client))
    assert len(requests) == 3
    assert requests[0] == requests[1] == requests[2]
    assert queue.summary()['events']['transport'] == 1
    assert queue.summary()['events']['response_format'] == 1
    cost = summarize(ledger)
    assert cost['requests'] == 3 and cost['http_errors'] == 1
    assert cost['billed_usd_known'] == pytest.approx(.02)  # bad JSON is still billed


def test_engine_counts_one_candidate_after_two_llm_attempts(queue, monkeypatch):
    op = make_operator(monkeypatch)
    parent = Program(code='def entrypoint(panel): return panel')
    saved, metrics, selections, requests = {parent.id: parent}, [], [], []

    def select(elites):
        selections.append([p.id for p in elites])
        yield [parent]

    async def invoke(messages):
        requests.append(messages)
        if len(requests) == 1:
            raise httpx.ConnectError('temporary')
        return MutationStructuredOutput(archetype='test', justification='test', code='def entrypoint(panel): return panel')

    async def get(key):
        return saved.get(key)

    async def put(program):
        saved[program.id] = program

    op.agent.structured_llm = SimpleNamespace(ainvoke=invoke)
    engine = object.__new__(ReliableEvolutionEngine)
    engine._generation_queue, engine._generation_operator = queue, op
    engine._generation_settings = {'model_name': 'test-model'}
    engine.config = SimpleNamespace(parent_selector=SimpleNamespace(create_parent_iterator=select))
    engine.storage = SimpleNamespace(get=get, add=put)
    engine.state = SimpleNamespace(update_program=put)
    engine.metrics = SimpleNamespace(total_generations=3, record_mutation_metrics=lambda *x: metrics.append(x))
    engine._cached_elites, engine._in_flight, engine._epoch_mutants = [parent], set(), 0

    async def exercise():
        engine._in_flight_lock = asyncio.Lock()
        engine._in_flight_sema = asyncio.Semaphore(1)
        await engine._in_flight_sema.acquire()
        await engine._produce_one_mutant()

    asyncio.run(exercise())
    assert len(requests) == 2 and requests[0] == requests[1]
    assert selections == [[parent.id]]
    assert engine._epoch_mutants == 1 and len(engine._in_flight) == 1
    assert len(saved) == 2 and metrics == [(1, 0)]
    child = saved[next(iter(engine._in_flight))]
    assert child.get_metadata('generation_request_attempts') == 2
    assert child.get_metadata('iteration') == 3
    assert queue.get(child.id)['state'] == 'persisted'
