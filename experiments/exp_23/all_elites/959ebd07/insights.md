# Factor `959ebd07` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bd6c82fe`; explore=`daebda2b`; inspirations=`10e6b45d`, `ccdaa1c7`

## Why this mutation
The factor currently suffers from redundant momentum style correlation and poor consistency; I am introducing a volume-price divergence mechanism (VWAP-deviation) and shortening the decay window to improve responsiveness.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_overshadowing][rigid][high]
- [signal_tuning][beneficial][high]

## Concrete changes from the parent
1. **Integrated VWAP-price divergence as a liquidity-aware signal component.** — Comparing price to VWAP captures intra-day institutional accumulation or distribution, providing alpha that is distinct from simple return momentum and reducing style correlation.
2. **Reduced DECAYLINEAR smoothing window from 120 to 45.** — Shortening the decay window increases the responsiveness of the factor to recent microstructure shifts, helping to capture alpha that was previously smoothed away by a overly restrictive 120-day horizon.

