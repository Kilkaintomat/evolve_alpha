"""Launch a separate detached dashboard for each calculation request."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from urllib.parse import urlencode
import uuid

from .runner import PROJECT, environment


def start_view(root, *, port=8765, run_id=None, plugins=(), open_browser=False, timeout=15):
    """Wait for the child's actual bind result, then return its PID and deep link.

    The child chooses a free port while binding; an existing service is never
    reused or stopped. The SQLite root is shared, while each link selects its
    own run. Closing the browser/CLI does not stop either calculation or view.
    """
    if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("Port must be an integer in 0..65535")
    folder = Path(root).resolve()/'viewers'
    folder.mkdir(parents=True, exist_ok=True)
    tag = uuid.uuid4().hex
    ready, log = folder/(tag+'.json'), folder/(tag+'.log')
    command = [sys.executable, '-m', 'alpha_view', '--root', str(folder.parent),
               'serve', '--port', str(port), '--ready-file', str(ready)]
    for plugin in plugins:
        command += ['--plugin', plugin]
    with log.open('ab', buffering=0) as output:
        child = subprocess.Popen(command, cwd=PROJECT, env=environment(),
                                 stdin=subprocess.DEVNULL, stdout=output, stderr=output,
                                 start_new_session=True, close_fds=True)
    try:
        deadline = time.monotonic()+timeout
        while not ready.exists():
            if child.poll() is not None:
                raise RuntimeError('Dashboard exited; see '+str(log))
            if time.monotonic() >= deadline:
                raise TimeoutError('Dashboard startup timed out; see '+str(log))
            time.sleep(0.05)
        result = json.loads(ready.read_text(encoding='utf-8'))
        result['url'] = result['base_url']+'/'
        if run_id is not None:
            result['url'] += '?'+urlencode({'run': run_id})
        result['log'] = str(log)
        result['browser_opened'] = False
        if open_browser:
            import webbrowser
            try:
                result['browser_opened'] = bool(webbrowser.open(result['url']))
            except webbrowser.Error:
                pass
        threading.Thread(target=child.wait, daemon=True).start()
        return result
    except BaseException:
        child.terminate()
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=3)
        raise
    finally:
        ready.unlink(missing_ok=True)
