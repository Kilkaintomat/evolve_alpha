# Factor `01cc0ef5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`055f7b59`; explore=`a83f71c3`; inspirations=`26bf3e6d`, `227f4766`

## Why this mutation
I am synthesizing the high-performing momentum/liquidity mechanism of Parent 1 with the microstructure-aware price-pressure signal found in recent successful inspirations. This implementation introduces a beta-residualized liquidity-flow mechanism that uses a 60-day lookback to address the information horizon issues while incorporating a volume-based anomaly to enhance long-term alpha.

## Insights used
- mechanism_expansion
- risk_adjustment
- turnover_reduction

## Concrete changes from the parent
1. **Implemented a beta-residualized liquidity-flow factor by subtracting REGBETA(ret, mkt_ret, 250) * mkt_ret from raw returns before computing slope.** — This ensures the factor focuses on idiosyncratic alpha rather than market correlation, improving the beta-neutral book (B2) performance as indicated by lineage metrics.
2. **Standardized signal calculation using a 60-day lookback window for the EMA decay.** — Extending the lookback from 20 to 60 bars stabilizes the signal, reducing turnover churn as identified in the insights, and aligns the information horizon with more persistent behavioral patterns.
3. **Added an Amihud-like proxy (abs_ret / value) as a liquidity-weighting denominator.** — This penalizes spurious price moves occurring on low volume, which is a known beneficial mechanism for reducing noise and improving signal conviction.

