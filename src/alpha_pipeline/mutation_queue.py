"""Private, durable generation jobs; independent of Python evaluation retries."""
from __future__ import annotations

import asyncio
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import sqlite3
import time
from uuid import uuid4

import httpx
from langchain_core.exceptions import OutputParserException
from openai import APIConnectionError, APIStatusError, APITimeoutError
from pydantic import ValidationError


class ResponseFormatError(ValueError):
    pass


def failure_kind(exc):
    if isinstance(exc, (ResponseFormatError, OutputParserException,
                        ValidationError, json.JSONDecodeError)):
        return 'response_format'
    if isinstance(exc, APIStatusError):
        return ('transport' if exc.status_code in (408, 409, 429)
                or exc.status_code >= 500 else 'permanent_api')
    if isinstance(exc, (APIConnectionError, APITimeoutError, httpx.TransportError,
                        TimeoutError, ConnectionError)):
        return 'transport'
    return 'internal'


def retry_after(exc):
    """Provider Retry-After is a minimum, including HTTP-date form."""
    from email.utils import parsedate_to_datetime
    value = getattr(getattr(exc, 'response', None), 'headers', {}).get('retry-after')
    if not value:
        return 0.
    try:
        return max(0., float(value))
    except ValueError:
        try:
            return max(0., parsedate_to_datetime(value).timestamp() - time.time())
        except (TypeError, ValueError, OverflowError):
            return 0.


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


class MutationQueue:
    """One engine owns the journal. Coroutine claims never overlap.

    A job becomes persisted only after Redis acknowledges its deterministic ID.
    An interrupted ready job reuses its saved response without another LLM call.
    """

    def __init__(self, path, binding, *, max_attempts=4, max_age=1800.,
                 attempt_timeout=180., base_delay=2., max_delay=30.):
        if max_attempts < 1 or max_age <= 0 or attempt_timeout <= 0 or base_delay < 0 or max_delay < base_delay:
            raise ValueError('Invalid mutation retry limits')
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.path)+'.lock', os.O_CREAT | os.O_RDWR, 0o600)
        self.lock = os.fdopen(fd, 'a')
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lock.close()
            raise RuntimeError('Another engine owns this mutation journal') from None
        self.busy = set()
        self.max_attempts, self.max_age = max_attempts, max_age
        self.attempt_timeout = attempt_timeout
        self.base_delay, self.max_delay = base_delay, max_delay
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600)
            os.close(fd)
            os.chmod(self.path, 0o600)
            self.db = sqlite3.connect(self.path)
            self.db.row_factory = sqlite3.Row
            self.db.execute('PRAGMA synchronous=FULL')
            self.db.executescript('''
                CREATE TABLE IF NOT EXISTS config (binding TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, state TEXT NOT NULL, payload TEXT NOT NULL,
                    response TEXT, attempts INTEGER NOT NULL DEFAULT 0,
                    created REAL NOT NULL, deadline REAL NOT NULL, next_at REAL NOT NULL,
                    attempt_limit INTEGER NOT NULL, error_kind TEXT);
                CREATE TABLE IF NOT EXISTS events (
                    job_id TEXT NOT NULL, at REAL NOT NULL, kind TEXT NOT NULL,
                    detail TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS jobs_pending ON jobs(state,created,id);
            ''')
            fingerprint = hashlib.sha256(encode(binding).encode()).hexdigest()
            row = self.db.execute('SELECT binding FROM config').fetchone()
            if row and row[0] != fingerprint:
                raise ValueError('Journal belongs to different model, data or run settings')
            with self.db:
                if not row:
                    self.db.execute('INSERT INTO config VALUES (?)', (fingerprint,))
                self.db.execute("UPDATE jobs SET state=CASE WHEN response IS NULL THEN 'pending' ELSE 'ready' END WHERE state='running'")
        except BaseException:
            if hasattr(self, 'db'):
                self.db.close()
            self.lock.close()
            raise

    def close(self):
        self.db.close()
        self.lock.close()

    def get(self, job_id):
        row = dict(self.db.execute('SELECT * FROM jobs WHERE id=?', (job_id,)).fetchone())
        row['payload'] = json.loads(row['payload'])
        row['response'] = json.loads(row['response']) if row['response'] else None
        return row

    def enqueue(self, payload):
        job_id, now = str(uuid4()), time.time()
        with self.db:
            self.db.execute('INSERT INTO jobs(id,state,payload,created,deadline,next_at,attempt_limit) VALUES (?,?,?,?,?,?,?)',
                            (job_id, 'pending', encode(payload), now, now+self.max_age, now, self.max_attempts))
        return job_id

    def claim(self):
        for row in self.db.execute("SELECT id FROM jobs WHERE state IN ('pending','ready') ORDER BY created,id"):
            if row['id'] not in self.busy:
                job_id = row['id']
                self.busy.add(job_id)
                with self.db:
                    self.db.execute("UPDATE jobs SET state='running' WHERE id=?", (job_id,))
                return job_id
        return None

    def release(self, job_id):
        with self.db:
            self.db.execute("UPDATE jobs SET state=CASE WHEN response IS NULL THEN 'pending' ELSE 'ready' END WHERE id=? AND state='running'", (job_id,))
        self.busy.discard(job_id)

    def event(self, job_id, kind, detail=''):
        # No exception messages: provider errors may contain credentials/URLs.
        with self.db:
            self.db.execute('INSERT INTO events VALUES (?,?,?,?)', (job_id, time.time(), kind, detail))

    def finish(self, job_id, state, kind=None):
        with self.db:
            self.db.execute('UPDATE jobs SET state=?,error_kind=? WHERE id=?', (state, kind, job_id))
        self.event(job_id, state, kind or '')

    def summary(self):
        return {
            'states': dict(self.db.execute('SELECT state,COUNT(*) FROM jobs GROUP BY state').fetchall()),
            'events': dict(self.db.execute('SELECT kind,COUNT(*) FROM events GROUP BY kind').fetchall()),
        }

    async def generate(self, job_id, invoke):
        while True:
            job = self.get(job_id)
            if job['response'] is not None:
                return job['response']
            now = time.time()
            if job['attempts'] >= job['attempt_limit'] or now >= job['deadline']:
                self.finish(job_id, 'failed', 'retry_exhausted')
                return None
            delay = max(0., job['next_at']-now)
            if delay >= job['deadline']-now:
                self.finish(job_id, 'failed', 'retry_deadline')
                return None
            if delay:
                await asyncio.sleep(delay)
            remaining = job['deadline']-time.time()
            if remaining <= 0:
                continue
            with self.db:
                self.db.execute('UPDATE jobs SET attempts=attempts+1 WHERE id=?', (job_id,))
            self.event(job_id, 'request_attempt')
            try:
                response = await asyncio.wait_for(invoke(job['payload']),
                                                  timeout=min(self.attempt_timeout, remaining))
                encoded = encode(response)
            except asyncio.CancelledError:
                self.event(job_id, 'interrupted')
                raise
            except Exception as exc:
                kind = failure_kind(exc)
                self.event(job_id, kind, type(exc).__name__)
                if kind not in ('transport', 'response_format'):
                    self.finish(job_id, 'failed', kind)
                    if kind == 'internal':
                        raise
                    return None
                attempt = job['attempts']+1
                pause = min(self.max_delay, self.base_delay*2**min(attempt-1, 10))
                pause = max(retry_after(exc), pause*random.uniform(1., 1.25))
                with self.db:
                    self.db.execute('UPDATE jobs SET next_at=?,error_kind=? WHERE id=?',
                                    (time.time()+pause, kind, job_id))
                continue
            with self.db:
                self.db.execute("UPDATE jobs SET response=?,state='ready',error_kind=NULL WHERE id=?", (encoded, job_id))
            self.event(job_id, 'response_saved')
            return response
