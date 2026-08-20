# Factor `7da58e2a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b37f8fc3`; explore=`4f11ae57`; inspirations=`25844ca2`, `c021bc42`

## Why this mutation
I am introducing a regime-aware sentiment filter using the Brent oil price to address the poor Martin ratio, while concurrently increasing the EMA lookback periods to reduce excessive turnover. These changes preserve the successful structural microstructure foundation while improving signal persistence and robustness.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][fragile][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Increased EMA lookback parameters from 20/60/126 to 40/120/252.** — Increasing lookback periods smooths out idiosyncratic noise and aligns the factor with longer-term trends, which directly addresses the high signal turnover and improves the RankICIR.
2. **Added a Brent-conditioned sentiment filter to the composite signal.** — Incorporating the trend of Brent changes (via 20-day EMA slope) provides a conditional filter that helps the factor adapt to macro-regime shifts, potentially fixing the Martin ratio issues observed in volatile periods.

