"""Exercise the detached wrapper with stale tmux environment and no LLM calls."""
from pathlib import Path
import json
import os
import shutil
import shlex
import subprocess
import sys

import pytest


@pytest.mark.skipif(not hasattr(os, 'sched_getaffinity'), reason='Linux launcher')
def test_detached_launch_preserves_resources_and_model(tmp_path):
    scripts = tmp_path/'scripts'
    scripts.mkdir()
    source = Path(__file__).parents[1]/'scripts/run_parallel.sh'
    shutil.copy2(source,scripts/'run_parallel.sh')
    (scripts/'parallel_env.sh').write_text('''export ALPHA_EXECUTOR_WORKERS="${ALPHA_EXECUTOR_WORKERS:-35}"
export ALPHA_FACTOR_TIMEOUT_SECONDS="${ALPHA_FACTOR_TIMEOUT_SECONDS:-240}"
export ALPHA_FACTOR_MEMORY_MB="${ALPHA_FACTOR_MEMORY_MB:-8192}"
export ALPHA_LLM_MODEL="${ALPHA_LLM_MODEL:-default}"
''')
    (scripts/'robust_preflight.py').write_text("from pathlib import Path; Path('preflight.ok').touch()\n")
    (scripts/'run_alpha.sh').write_text('''.venv/bin/python - <<'PY'
import json,os
from pathlib import Path
Path('received.json').write_text(json.dumps({k:os.environ.get(k) for k in ['ALPHA_EXECUTOR_WORKERS','ALPHA_CPU_LIST','ALPHA_LLM_MODEL','ALPHA_FACTOR_TIMEOUT_SECONDS','ALPHA_FACTOR_MEMORY_MB','ALPHA_PROXY_CONFIG','ALPHA_RUN_IN_TMUX','ALPHA_MUTATION_MAX_ATTEMPTS','ALPHA_MUTATION_TIMEOUT_SECONDS','ALPHA_MUTATION_MAX_AGE_SECONDS']}))
PY
''')
    bin_dir = tmp_path/'bin'
    bin_dir.mkdir()
    # Simulate an already-running tmux server; only explicit -e values survive.
    tmux = bin_dir/'tmux'
    tmux.write_text('#!'+sys.executable+'''\nimport os,sys,subprocess
args=sys.argv[1:]; env=dict(os.environ)
for key in list(env):
 if key.startswith('ALPHA_'): env.pop(key)
env['ALPHA_EXECUTOR_WORKERS']='1'
env['ALPHA_LLM_MODEL']='stale-server-model'
for i,arg in enumerate(args):
 if arg=='-e':
  k,v=args[i+1].split('=',1); env[k]=v
raise SystemExit(subprocess.run(['bash','-c',args[-1]],env=env).returncode)
''')
    tmux.chmod(0o755)
    py = tmp_path/'.venv/bin/python'
    py.parent.mkdir(parents=True)
    # Relocating a venv interpreter symlink can lose its stdlib prefix (uv).
    py.write_text('#!/bin/sh\nexec '+shlex.quote(sys.executable)+' "$@"\n')
    py.chmod(0o755)
    cpus=','.join(map(str,sorted(os.sched_getaffinity(0))[:2]))
    env=dict(os.environ,PATH=str(bin_dir)+os.pathsep+os.environ['PATH'],
             ALPHA_EXECUTOR_WORKERS='2',ALPHA_CPU_LIST=cpus,
             ALPHA_FACTOR_TIMEOUT_SECONDS='17',ALPHA_FACTOR_MEMORY_MB='1024',
             ALPHA_MUTATION_MAX_ATTEMPTS='3', ALPHA_MUTATION_TIMEOUT_SECONDS='42',
             ALPHA_MUTATION_MAX_AGE_SECONDS='600',
             ALPHA_PROXY_CONFIG=str(tmp_path/'primary.json'))
    env.pop('ALPHA_PARALLEL_LAUNCH_IN_TMUX',None)
    proc=subprocess.run(['bash',str(scripts/'run_parallel.sh'),'--name','exp60099',
                         '--model','explicit-model'],env=env,capture_output=True)
    log=tmp_path/'reports/parallel/exp60099_launch.log'
    assert proc.returncode==0, (proc.stderr.decode(),log.read_text() if log.exists() else '')
    received=json.loads((tmp_path/'received.json').read_text())
    assert received['ALPHA_EXECUTOR_WORKERS']=='2'
    assert received['ALPHA_CPU_LIST']==cpus
    assert received['ALPHA_LLM_MODEL']=='explicit-model'
    assert received['ALPHA_FACTOR_TIMEOUT_SECONDS']=='17'
    assert received['ALPHA_FACTOR_MEMORY_MB']=='1024'
    assert received['ALPHA_PROXY_CONFIG']==str(tmp_path/'primary.json')
    assert received['ALPHA_RUN_IN_TMUX']=='1'
    assert received['ALPHA_MUTATION_MAX_ATTEMPTS']=='3'
    assert received['ALPHA_MUTATION_TIMEOUT_SECONDS']=='42'
    assert received['ALPHA_MUTATION_MAX_AGE_SECONDS']=='600'
    assert (tmp_path/'preflight.ok').exists()
