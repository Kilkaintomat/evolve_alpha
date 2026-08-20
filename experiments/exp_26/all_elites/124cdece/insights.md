# Factor `124cdece` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1cd8c57a`; explore=`96d7924b`; inspirations=`f2c5f967`, `6c171880`

## Why this mutation
This model addresses the high turnover and poor consistency of the parent by integrating a more stable and theoretically grounded microstructure component (the Amihud liquidity ratio) alongside a robust regime-conditioned gap signal. By replacing the brittle beta-neutral lead-lag regression with a liquidity-weighted gap signal, we reduce noise and stabilize ranking behavior for the beta-neutral book.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [signal_refinement][beneficial][medium]

## Concrete changes from the parent
1. **Integration of the Amihud liquidity proxy (daily return / value) to weight signals dynamically.** — Liquidity-based weighting effectively mutes signals when the market is illiquid or during noise-heavy periods, improving the reliability of the cross-sectional ranking.
2. **Replacement of market-lead-lag regression with a liquidity-weighted overnight gap anomaly.** — Overnight gaps provide a structural information diffusion signal that is less prone to the regime-instability noted in the parent's lead-lag beta estimator.
3. **Transition from DECAYLINEAR(10) to a more persistent 60-day EMA smoothing.** — Extending the smoothing window directly targets the high turnover (47.1) observed in the lineage, aligning the factor's duration with the desired 10x annual turnover target.

