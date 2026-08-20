# Factor `2011a830` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`185356de`; explore=`26bf3e6d`; inspirations=`055f7b59`, `f845bf86`

## Why this mutation
I am combining the microstructure pressure signal with an overnight gap component to improve alpha diversification, while replacing the rigid Parkinson volatility filter with a rank-based liquidity-adjusted normalization to reduce sensitivity to volatility outliers. This approach directly addresses the negative B2 PnL and high turnover issues by focusing on robust, idiosyncratic signal components.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [new_mechanism]

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted overnight gap component to the microstructure signal; specifically, combined open-to-close reversal with a Rank-based Amihud liquidity dampenener.** — The overnight gap provides a distinct signal from intraday microstructure pressure, and rank-based liquidity scaling makes the signal more robust to outliers compared to simple division by raw Amihud metrics.
2. **Replaced the volatile Parkinson-based denominator with a smoothed, rank-normalized idiosyncratic volatility measure.** — Using rank-normalized volatility reduces extreme values caused by market-wide turbulence, which previously distorted the signal during regime shifts and inflated turnover.

