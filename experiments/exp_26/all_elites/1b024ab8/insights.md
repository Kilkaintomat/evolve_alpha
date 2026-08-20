# Factor `1b024ab8` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1a86bfb5`; explore=`891667bd`; inspirations=`a0fe1db4`, `164a27db`

## Why this mutation
The previous mechanism was overly persistent and lacked short-term alpha signals, leading to near-zero RankIC. I have introduced a multi-frequency signal approach that combines a fast reversal component (1-day price return lag) with a slow trend-following component (60-day PV-correlation), and applied a cross-sectional residualization to ensure pure beta neutrality.

## Insights used
- [strategy_mutation][harmful][high]: The current signal blends return and PV-correlation (0.5/0.5). Evidence: rank_ic is 0.0003, indicating near-zero predictive power.
- [parameter_tuning][rigid][high]: Factor autocorr is 0.992, indicating excessive smoothness from the 252-day DECAYLINEAR. This leads to stale signals and low IC.
- [mechanism_design][beneficial][high]: The idiosyncratic risk dampener uses Parkinson vol, but the beta-neutralization is naive.

## Concrete changes from the parent
1. **Implemented a dual-frequency signal structure: a fast reversal component (1-day lag) and a structural PV-correlation trend component.** — Combining signals with different decay characteristics prevents the signal from becoming stale while retaining long-term conviction, which directly addresses the near-zero RankIC and excessive 252-day smoothing found in the parent.
2. **Replaced naive time-series beta regression with a cross-sectional ZSCORE-based residualization against market returns.** — Cross-sectional residualization is more robust for beta-neutral books and avoids the collinearity and error-accumulation issues of rolling OLS regressions, improving the quality of the beta-neutral signal.
3. **Reduced signal decay window from 252 days to 30 days.** — The extreme smoothness was causing signal decay and low reactivity; a 30-day window is sufficient to filter noise without losing the signal within the T+1 execution horizon.

