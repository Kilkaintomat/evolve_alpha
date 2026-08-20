# Factor `344fed6a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba275127`; explore=`8c148e5c`; inspirations=`e33e220b`, `2ae9d9e2`

## Why this mutation
I introduced a dual-layer regime modulation using a longer 60-day USDRUB trend window to improve macro stability and incorporated an intrinsic volume-weighted gap measure to reduce signal noise. By adjusting the Amihud liquidity gate sensitivity, I stabilized universe coverage during high-volatility regimes, addressing the fragile performance of previous thresholding.

## Insights used
- [parameter_tuning][beneficial][medium]
- [mechanism_design][fragile][medium]
- [liquidity_gate][rigid][medium]

## Concrete changes from the parent
1. **Extended the macro-regime conditioning window and refined the liquidity-gate sigmoid sensitivity.** — Increasing the USDRUB trend window to 60 days provides a more robust indicator of sustained FX regimes, while reducing the sigmoid sensitivity in the Amihud gate to 5.0 prevents excessive signal suppression during high-liquidity regimes.
2. **Replaced the additive gap_alpha component with a volume-weighted cross-sectional ranking.** — Scaling by volume-relative turnover identifies 'high-conviction' gaps driven by informed participants, reducing noise from shallow overnight gaps and improving the consistency of the reversal mechanism.

