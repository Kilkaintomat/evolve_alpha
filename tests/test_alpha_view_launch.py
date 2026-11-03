"""Actual occupied sockets, concurrent launches and detached view lifecycle."""
from concurrent.futures import ThreadPoolExecutor
import errno
import json
import os
import signal
import socket
import tempfile
from urllib.request import urlopen
from unittest.mock import Mock

import pytest
from alpha_view.launch import start_view
from alpha_view.ports import bind_available


def test_binding_retries_only_address_in_use():
    factory = Mock(side_effect=[OSError(errno.EADDRINUSE, 'busy'), 'bound'])
    assert bind_available(factory, 8766) == 'bound'
    assert [c.args[0] for c in factory.call_args_list] == [8766, 8767]
    for error in [errno.EACCES, errno.EINVAL]:
        factory = Mock(side_effect=OSError(error, 'fail'))
        with pytest.raises(OSError):
            bind_available(factory, 8766)
        assert factory.call_count == 1
    with pytest.raises(OSError):
        bind_available(Mock(side_effect=OSError(errno.EADDRINUSE, 'busy')), 8766, strict=True)


def test_concurrent_views_skip_occupied_port_without_touching_it():
    with tempfile.TemporaryDirectory() as root, socket.socket() as occupied:
        occupied.bind(('127.0.0.1', 0))
        occupied.listen()
        first = occupied.getsockname()[1]
        views = []
        try:
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(start_view, root, port=first, run_id='new') for _ in range(2)]
                for future in futures:
                    views.append(future.result())
            assert len({v['port'] for v in views}) == 2
            assert all(v['port'] > first for v in views)
            assert occupied.getsockname()[1] == first
            for view in views:
                with urlopen(view['base_url']+'/api/runs', timeout=5) as response:
                    assert json.load(response) == {'runs': []}
                assert view['url'].endswith('/?run=new')
        finally:
            for view in views:
                os.kill(view['pid'], signal.SIGTERM)
