# Factor `0df0c3c7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7d7e9a87`; explore=`71884152`; inspirations=`d1e10707`, `85385215`

## Why this mutation
The new factor enhances the robust but slow directional count by surfacing volume-price microstructure trends (VWAP-close divergence) and volatility-stabilization, addressing both the high MDD risk and the information redundancy observed in the parent.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.

## Concrete changes from the parent
1. **Introduced a VWAP-based microstructure divergence signal and volatility-scaled directional momentum.** — Replacing a raw directional count with a volume-aware divergence measure (VWAP vs Close) captures liquidity-constrained price discovery, while TS_STD scaling dampens the risk of high-volatility regimes, mitigating the observed MDD issues.

