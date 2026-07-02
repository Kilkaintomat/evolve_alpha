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
]
