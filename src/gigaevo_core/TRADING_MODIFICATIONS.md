# Trading modifications of GigaEvo

GigaEvo adapted for trading by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin.

The base engine is GigaEvo (gigaevo-core), MIT License, Copyright (c) 2025 AI Research.
The license text in [LICENSE](LICENSE) is kept byte for byte. The engine was ported into
evolve_alpha on 2026-06-15 (commit `47ccad67a`) from the GigaEvo copy used in
evolve_strategies. The lists below come from `git diff 47ccad67a HEAD -- src/gigaevo_core`
and cover the work done in this repository after the port.

## Files added in this repository

| File | Content |
|---|---|
| `gigaevo/evolution/mutation/role_operator.py` | Role-aware mutation operator: stamps the exploit, explore and inspiration roles of the parents into the child metadata |
| `config/algorithm/factor_3d.yaml` | MAP-Elites grid of the factor contour, 5 x 4 x 3 cells over IC decay horizon, rank autocorrelation and complexity |
| `config/algorithm/factor_3d_roles.yaml` | The same grid with role-based parent selection on a 10-elite slate |
| `config/algorithm/factor_3d_roles_wide.yaml` | Wider grid for the 448-seed pool `alpha_448` |
| `config/experiment/alpha_factors.yaml` | Experiment preset of the alpha factor contour |
| `config/pipeline/with_context_prefix.yaml` | Context pipeline with the prefix causality stage from `src/alpha_pipeline` |
| `config/llm/gemini35_flash.yaml`, `config/llm/openrouter.yaml` | Model endpoint presets |

## Engine files changed for the factor contour

| File | Change |
|---|---|
| `gigaevo/evolution/mutation/parent_selector.py` | `RoleBasedParentSelector`: exploit and explore parents plus inspirations |
| `gigaevo/programs/constants.py` | Look-ahead patterns rejected at evolution time (negative shifts, backward fill, centered windows, time reversal, constant fill of missing names) |
| `gigaevo/database/program_storage.py`, `gigaevo/database/redis_program_storage.py`, `gigaevo/database/state_manager.py` | Status-set repair after interrupted writes, `return_ids` for batch transitions, oversized stage outputs dropped from the persisted copy |
| `gigaevo/runner/dag_runner.py`, `gigaevo/evolution/engine/core.py` | QUEUED to RUNNING written before tasks start, periodic cleanup of ids whose stored state disagrees with their status set |
| `gigaevo/utils/metrics_tracker.py` | Population reads in bounded chunks |
| `gigaevo/llm/agents/base.py`, `gigaevo/llm/agents/mutation.py` | Retry of truncated structured answers, removal of orphan quote lines when that repairs the code |
| `gigaevo/programs/dag/automata.py`, `gigaevo/programs/stages/base.py`, `gigaevo/programs/stages/python_executors/execution.py` | Stages know which inputs have a producer, a wired context input that arrives empty raises `MissingContextInputError` |
| `gigaevo/programs/stages/python_executors/wrapper.py` | Oversized worker replies are drained before the error is raised |
| `gigaevo/entrypoint/constants.py`, `gigaevo/entrypoint/default_pipelines.py`, `gigaevo/entrypoint/evolution_context.py` | Output size cap read from `GIGAEVO_MAX_OUTPUT_SIZE` with a 64 MB default, LLM wrapper typed as a LangChain `Runnable` |
| `gigaevo/problems/initial_loaders.py` | Underscore-prefixed files of a seed package are not loaded as programs |
| `gigaevo/memory/__init__.py`, `gigaevo/memory/shared_memory/__init__.py` | Lazy imports, so the default pipeline does not load embedding models |

Prompts in `gigaevo/prompts/` are unchanged since the port.
