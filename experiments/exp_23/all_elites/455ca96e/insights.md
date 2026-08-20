# Factor `455ca96e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`518b9a42`; explore=`d0474f9f`; inspirations=`e76ae531`, `eed5ee21`

## Why this mutation
The previous lineage suffered from high signal churn and poor beta-neutral performance. This mutation replaces the brittle macro-conditioning and simple directional counts with a robust microstructure-based anomaly (Corwin-Schultz spread) combined with an abnormal volume filter, improving both signal quality and risk-adjusted returns.

## Insights used
- Replace this with a more robust microstructure-based anomaly, such as the Corwin-Schultz spread estimator or Amihud liquidity measure, to improve IC.
- Explore an 'abnormal volume' mechanism (current volume vs 60-day average) to identify stocks with impending price action.
- Add a residualization step: subtract the market return beta (REGBETA) from the final signal before ranking to ensure purely alpha-driven performance.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimator for microstructure alpha.** — Corwin-Schultz uses high/low price ratios to estimate the effective bid-ask spread; high spreads correlate with higher future returns due to liquidity risk premiums.
2. **Added abnormal volume ratio as a filter.** — Calculates the ratio of current volume to 60-day average volume to identify active stocks, ensuring alpha is captured during high-conviction events.
3. **Applied beta-residualization to the rank-ordered signal.** — Ensures the final factor is orthogonal to market beta, preventing accidental macro-exposure and improving beta-neutral book performance.

