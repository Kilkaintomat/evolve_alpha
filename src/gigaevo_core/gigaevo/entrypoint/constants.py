DEFAULT_SIMPLE_STAGE_TIMEOUT = 2400
DEFAULT_DAG_CONCURRENCY = 8
DEFAULT_OPTIMIZATION_TIME_BUDGET_FRACTION = 0.75
MAX_CODE_LENGTH = 30000  # tokens
DEFAULT_MAX_INSIGHTS = 8
import os

MAX_MEMORY_MB = 32768  # 32GB (Enforced via polling RSS, safe for JAX)
# 64MB default fits the daily alpha_factors context (~33MB pickled). The intraday_hour
# contour ships an hourly panel (~219MB pickled), so the launcher raises the cap via env.
MAX_OUTPUT_SIZE = int(os.environ.get("GIGAEVO_MAX_OUTPUT_SIZE", str(64 * 1024 * 1024)))
