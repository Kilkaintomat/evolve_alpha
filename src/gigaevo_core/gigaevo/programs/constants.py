DANGEROUS_PATTERNS = [
    r"\bimport\s+os\b",
    r"\bimport\s+subprocess\b",
    r"\bimport\s+sys\b",
    r"\bimport\s+shutil\b",
    r"\bimport\s+glob\b",
    r"\bimport\s+socket\b",
    r"\bimport\s+urllib\b",
    r"\bimport\s+requests\b",
    r"\bimport\s+pickle\b",
    r"\bimportlib\b",
    r"\b__import__\s*\(",
    r"\beval\s*\(",
    r"\bexec\s*\(",
    r"\bopen\s*\(",
    r"\bfile\s*\(",
    r"\binput\s*\(",
    r"\braw_input\s*\(",
    # look-ahead guards: causal factor/strategy code never shifts into the future
    r"\.shift\s*\(\s*-",
    r"pct_change\s*\(\s*-",
    r"\.diff\s*\(\s*-",
    r"shift\s*\(\s*periods\s*=\s*-",
    # helper-op bypass: SHIFT(x, -5) / DELTA(x, -5) call .shift(-5) internally
    r"\bSHIFT\s*\([^)]*,\s*-",
    r"\bDELTA\s*\([^)]*,\s*-",
    # backward fill pulls future values into the past
    r"\.bfill\s*\(",
    r"backfill",
    r"method\s*=\s*['\"]bfill['\"]",
    # interpolation fills interior NaNs using later points
    r"\.interpolate\s*\(",
    # centered rolling windows average future bars into the current row
    r"center\s*=\s*True",
    # reversing the time axis turns trailing windows into leading ones
    # (cross-sectional rank(ascending=False) is fine; index reversal is not)
    r"\[\s*::\s*-1\s*\]",
    r"sort_index\s*\([^)]*ascending\s*=\s*False",
    # point-in-time universe guard (2026-07-24 leak audit): filling a structural
    # cross-sectional NaN with a numeric constant (the `unstack('secid').fillna(0)` idiom)
    # drops a not-yet-listed name into past cross-sections, so the rank of the live names
    # depends on which names will list in the FUTURE. This idiom is absent from every seed
    # yet the LLM's reflexive `.fillna(0)` made ~90% of a prior archive fail the stage-2
    # prefix-replay. Only a NUMERIC-literal fill is caught (a leak); `.fillna(method=...)`,
    # `.ffill()`/`.bfill()` and `.fillna(series)` do not match. Fill along ONE name's own
    # past instead (a trailing window), never a constant across names.
    r"\.fillna\s*\(\s*[-+]?\.?\d",
    # partition-escape guards (2026-07-09 leak audit, C1): candidate code must consume
    # ONLY the panel handed to entrypoint — self-loading data files or project loaders
    # would expose gate/holdout partitions the fitness never saw
    r"read_parquet",
    r"read_csv",
    r"read_pickle",
    r"read_hdf",
    # NOTE: ValidateCodeStage compiles these with re.IGNORECASE — patterns must not
    # collide with English prose in comments/docstrings (a bare Path\s*\( matched
    # "...path (" in comments and killed legitimate mutants, 2026-07-09)
    r"load_panel",
    r"panel_loader",
    r"(?:from|import)\s+foundation\b",
    r"foundation\.",
    r"(?:from|import)\s+splits\b",
    r"\bpathlib\b",
    # partition-boundary date literals (M1): hardcoded 2020+ dates smuggle the LLM's
    # world knowledge of specific years into "causal" code; a factor has no business
    # date-conditioning around the fitness/gate/holdout boundaries
    r"['\"]20[2-3]\d-\d{2}-\d{2}['\"]",
    r"Timestamp\s*\(\s*['\"]20[2-3]\d",
]
