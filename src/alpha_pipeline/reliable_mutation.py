"""Durable LLM generation for the fast domain engine; core-v1 stays unchanged."""
from __future__ import annotations

import copy
import asyncio
import hashlib
import json
import os
import time
from pathlib import Path

from langchain_core.messages import messages_from_dict, messages_to_dict
from loguru import logger

from alpha_pipeline.local_context import context_reference
from alpha_pipeline.mutation_queue import MutationQueue, ResponseFormatError
from alpha_pipeline.observed_engine import ObservedEvolutionEngine
from gigaevo.evolution.mutation.base import MutationSpec
from gigaevo.evolution.mutation.constants import MUTATION_MEMORY_SELECTED_IDS_METADATA_KEY
from gigaevo.llm.agents.mutation import MutationStructuredOutput
from gigaevo.programs.program import Program


def model_settings(router):
    if len(router.models) != 1:
        raise ValueError('Durable alpha generation currently requires one fixed model')
    model = router.models[0]
    if model.max_retries != 0:
        raise ValueError('Durable generation requires llm.models.0.max_retries=0')
    return {key: getattr(model, key, None) for key in (
        'model_name', 'temperature', 'max_tokens', 'top_p', 'seed',
        'frequency_penalty', 'presence_penalty', 'extra_body', 'model_kwargs',
        'reasoning_effort', 'max_retries')}


def single_attempt_operator(operator):
    """Disable nested HTTP retries only for generation, not lineage/other agents."""
    router = copy.copy(operator.llm_wrapper)
    if len(router.models) != 1:
        raise ValueError('Durable alpha generation currently requires one fixed model')
    original = router.models[0]
    sync = original.root_client.with_options(max_retries=0)
    asynchronous = original.root_async_client.with_options(max_retries=0)
    model = original.model_copy(update={
        'max_retries': 0, 'root_client': sync, 'root_async_client': asynchronous,
        'client': sync.chat.completions, 'async_client': asynchronous.chat.completions,
    })
    router.models = [model]
    result = copy.copy(operator)
    result.llm_wrapper = router
    result.agent = copy.copy(operator.agent)
    result.agent.llm = router
    result.agent.structured_llm = router.with_structured_output(MutationStructuredOutput)
    return result


def freeze_job(operator, parents, iteration, settings):
    # Render once: neither parent selection nor dynamic prompts change on retry.
    state = operator.agent.build_prompt({
        'input': parents, 'mutation_mode': operator.mutation_mode, 'messages': [],
        'llm_response': None, 'final_code': '', 'mutation_label': '',
    })
    return {
        'parents': [json.loads(p.model_dump_json(exclude={'stage_results'})) for p in parents],
        'messages': messages_to_dict(state['messages']),
        'prompt_id': state.get('prompt_id'), 'mutation_mode': operator.mutation_mode,
        'iteration': iteration, 'model_settings': settings,
    }


class _SavedAgent:
    def __init__(self, result):
        self.result = result

    async def arun(self, **kwargs):
        return self.result


async def invoke_frozen(operator, payload):
    """Keep original response parsing, code normalization and parent-role metadata."""
    parents = [Program.model_validate(p) for p in payload['parents']]
    response = await operator.agent.structured_llm.ainvoke(messages_from_dict(payload['messages']))
    if not isinstance(response, MutationStructuredOutput):
        response = MutationStructuredOutput.model_validate(response)
    state = operator.agent.parse_response({
        'input': parents, 'mutation_mode': payload['mutation_mode'],
        'structured_output': response, 'llm_response': response,
        'metadata': {'model_used': payload['model_settings']['model_name']},
    })
    parsed = state.get('parsed_output', {})
    if not parsed.get('code', '').strip():
        raise ResponseFormatError('Response contains no usable code field')
    parsed['prompt_id'] = payload['prompt_id']
    # A private adapter per coroutine; never replace the shared operator's agent.
    frozen_operator = copy.copy(operator)
    frozen_operator.agent = _SavedAgent(parsed)
    spec = await frozen_operator.mutate_single(parents)
    if spec is None:
        raise ResponseFormatError('Mutation operator produced no specification')
    return json.loads(spec.model_dump_json())


async def persist_job(engine, queue, job_id, response):
    """Retry an uncertain Redis write with the same program UUID."""
    existing = await engine.storage.get(job_id)
    if existing is not None:
        if existing.get_metadata('generation_job_id') != job_id:
            raise RuntimeError('Generation job ID collides with another program')
        queue.finish(job_id, 'persisted')
        if job_id in getattr(engine, '_initial_program_ids', set()) or job_id in getattr(engine, '_in_flight', set()):
            return []
        # Redis may have committed a write whose acknowledgement was lost during
        # this run. Register that program in-flight instead of leaving an orphan.
        engine.metrics.record_mutation_metrics(1, 0)
        return [job_id]
    spec = MutationSpec.model_validate(response)
    program = Program.from_mutation_spec(spec)
    program.id = job_id
    job = queue.get(job_id)
    program.set_metadata('iteration', job['payload']['iteration'])
    program.set_metadata('generation_job_id', job_id)
    program.set_metadata('generation_request_attempts', job['attempts'])
    program.set_metadata('memory_used', any(
        p.get_metadata(MUTATION_MEMORY_SELECTED_IDS_METADATA_KEY) for p in spec.parents))
    await engine.storage.add(program)
    queue.finish(job_id, 'persisted')
    engine.metrics.record_mutation_metrics(1, 0)
    try:
        for parent in spec.parents:
            stored = await engine.storage.get(parent.id)
            if stored is not None:
                stored.lineage.add_child(job_id)
                await engine.state.update_program(stored)
    except BaseException as exc:
        # After persistence, return the ID even if optional lineage work fails.
        logger.warning('[GenerationQueue] saved job {}: lineage update {}', job_id, type(exc).__name__)
    return [job_id]


class ReliableEvolutionEngine(ObservedEvolutionEngine):
    """Same search and fitness, with resumable generation jobs."""

    def _open_generation_queue(self):
        self._generation_operator = single_attempt_operator(self.mutation_operator)
        settings = model_settings(self._generation_operator.llm_wrapper)
        directory = Path(self.mutation_operator.problem_context.problem_dir)
        binding = {
            'model_settings': settings,
            'context': context_reference(directory/'context.py'),
            'task_sha256': hashlib.sha256(self.mutation_operator.problem_context.task_description.encode()).hexdigest(),
            'mutation_mode': self.mutation_operator.mutation_mode,
            'strip_comments': self.mutation_operator.strip_comments_and_docstrings,
        }
        self._generation_settings = settings
        self._generation_queue = MutationQueue(
            os.environ['ALPHA_MUTATION_JOURNAL'], binding,
            max_attempts=int(os.environ.get('ALPHA_MUTATION_MAX_ATTEMPTS', '4')),
            max_age=float(os.environ.get('ALPHA_MUTATION_MAX_AGE_SECONDS', '1800')),
            attempt_timeout=float(os.environ.get('ALPHA_MUTATION_TIMEOUT_SECONDS', '180')),
        )

    async def _create_single_mutant(self, elites):
        delay = getattr(self, '_provider_backoff_until', 0.)-time.monotonic()
        if delay > 0:
            await asyncio.sleep(delay)
        queue = self._generation_queue
        job_id = queue.claim()
        if job_id is None:
            parents = next(iter(self.config.parent_selector.create_parent_iterator(elites)), None)
            if not parents:
                return []
            queue.enqueue(freeze_job(self._generation_operator, parents,
                                     self.metrics.total_generations, self._generation_settings))
            job_id = queue.claim()
        try:
            response = await queue.generate(job_id, lambda payload: invoke_frozen(self._generation_operator, payload))
            if response is None:
                logger.warning('[GenerationQueue] job {} failed: {}', job_id, queue.get(job_id)['error_kind'])
                self._provider_backoff_until = time.monotonic()+30.
                return []
            return await persist_job(self, queue, job_id, response)
        finally:
            queue.release(job_id)

    async def run(self):
        self._open_generation_queue()
        try:
            self._initial_program_ids = set(await self.storage.get_all_program_ids())
            return await super().run()
        finally:
            logger.info('[GenerationQueue] summary {}', self._generation_queue.summary())
            self._generation_queue.close()
