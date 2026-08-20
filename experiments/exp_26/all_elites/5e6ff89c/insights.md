# Factor `5e6ff89c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1ef608a`; explore=`33439000`; inspirations=`bee5edcc`, `2332149d`

## Why this mutation
The current factor suffers from extreme turnover and excessive sensitivity due to short windows, leading to noise-based ranking. By introducing a slower, macro-conditioned trend signal and combining it with a tempered microstructure component, we aim to stabilize the ranking and reduce costly turnover while preserving genuine informational anomalies.

## Insights used
- turnover_reduction
- mechanism_expansion
- information_horizon

## Concrete changes from the parent
1. **Increased EMA window from 5 days to 40 days and introduced a regime-based multiplier.** — This change directly addresses the high turnover reported (signal_turnover_ann: 88.3) by smoothing out transient price noise, forcing the factor to capture persistent trends rather than microstructure churn.
2. **Decomposed the return signal into overnight gaps and intraday drifts.** — Isolating overnight sentiment from daytime liquidity-driven drift captures distinct informational anomalies, preventing the factor from conflating noisy intraday liquidity with overnight fundamental shifts.

