# Factor `99aef0f8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b9d18694`; explore=`61e7879c`; inspirations=`c1a69629`, `e844ef45`

## Why this mutation
Reduced excessive smoothing window (90 to 25) to lower turnover regularizer drag and implemented a macro-conditioned tilt using USDRUB to capture liquidity-sensitive regime shifts. This preserves the core idiosyncratic mechanism while directly addressing the turnover-regularizer drag identified in the family lineage.

## Insights used
- The factor relies on DECAYLINEAR(90) which causes excessive smoothing (autocorr 0.992), leading to high turnover regularizer drag. Reduce the window to 20-30 to allow faster adaptation and better recency weighting.
- Introduce a macro-conditioned tilt using USDRUB or Brent trends as a multiplier for the gap signal. Current strategy ignores exogenous context, failing to capture regime shifts in the MOEX index.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 90 to 25 to improve signal agility.** — High smoothing windows increase the turnover regularizer penalty and lag behind regime shifts; reducing this window allows the strategy to capture alpha more responsively.
2. **Introduced USDRUB-based macro trend multiplier for the gap signal.** — Integrating exogenous macro context captures market-wide systemic risks not visible in stock-specific price data, better filtering performance during volatility spikes.

