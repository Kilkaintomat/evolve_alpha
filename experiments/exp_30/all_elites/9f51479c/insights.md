# Factor `9f51479c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3d70a220`; explore=`64c94fd4`; inspirations=`88a25a35`, `c175950c`

## Why this mutation
I am combining the robust reversal mechanics of Parent 1 with the beta-neutralization and liquidity-flow insights identified in Parent 2. By introducing a beta-residualized term and a volume-price divergence filter (VWAP-close), I aim to improve alpha extraction while maintaining the smoothed, low-turnover profile essential for the long-only book.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Beta-residualization of returns using REGBETA.** — Subtracting beta * market return removes systematic market exposure, focusing the signal on idiosyncratic alpha; this is critical for improving RankIC in beta-neutral space.
2. **Incorporation of price-volume divergence (VWAP vs. Close) as a liquidity pressure gauge.** — VWAP-close divergence captures liquidity-based friction that often precedes mean reversion, providing a structural reason for alpha that goes beyond raw momentum.
3. **Reduction of signal decay window from 60 to 15 bars.** — Shortening the decay window improves signal recency and reduces the lag-induced turnover penalty while balancing out-of-sample volatility.

