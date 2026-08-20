# Factor `1c407a9a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a9937ecd`; explore=`86ac84e8`; inspirations=`9739acdd`, `13b112e6`

## Why this mutation
I synthesized the robust price-volume interplay from the second parent with the structural residualization and smoothing techniques suggested by the insights. This approach targets higher alpha persistence by combining a liquidity-conditional price-volume correlation with market-residualization, effectively reducing beta-dependency and turnover.

## Insights used
- The current 10-day open-volume correlation shows high turnover (111.8) and poor ICIR (0.011). Replace the 10-day correlation with a longer window (e.g., 20-40) to increase signal stability and reduce turnover.
- Subtract beta-residualized components using REGBETA(o, mkt_ret, 252) to isolate alpha from index exposure.
- Exploit price-volume divergence by incorporating Amihud liquidity ratios or daily turnover ratio (turnover) as a conditioning filter for the existing correlation signal to suppress noise in illiquid names.

## Concrete changes from the parent
1. **Implemented a market-residualized correlation signal between open prices and volume.** — Residualizing against market returns removes systematic index exposure, while extending the correlation window from 10 to 40 days improves signal stability and reduces turnover regularizer penalties.
2. **Integrated an Amihud liquidity filter to condition the signal.** — Conditioning the correlation on the Amihud ratio (abs_ret / value) suppresses noise from illiquid intraday regimes, ensuring alpha is derived from meaningful price-volume adjustments.

