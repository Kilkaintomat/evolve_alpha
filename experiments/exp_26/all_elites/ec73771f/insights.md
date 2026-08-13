# Factor `ec73771f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ac75f69c`; explore=`04aa3cdc`; inspirations=`67ba5569`, `b63202a0`

## Why this mutation
The current signal suffers from excessive turnover and a lack of persistence. I am replacing the noisy raw-return trend with a beta-residualized 60-day trend and introducing a more robust, liquidity-adjusted reversion component using Amihud-style scaling to satisfy the beta-neutral execution requirements.

## Insights used
- strategy_mutation: The signal turnover (263.8) is high, incurring a 0.66 turnover penalty. Introduce stronger smoothing (or longer decay) into the final raw_signal to improve autocorrelation and reduce costs.
- strategy_mutation: The factor relies on raw ret, which is noisy. Use residualized return (ret - REGBETA(ret, mkt_ret, 252) * mkt_ret.shift(1)) to align with the beta-neutral execution goal.
- strategy_mutation: Current signal synthesizes trends and microstructure. Introduce a new mechanism: liquidity-adjusted reversal using Amihud (abs(ret)/value) or Corwin-Schultz spreads to capture microstructure frictions more robustly.

## Concrete changes from the parent
1. **Replaced noisy raw returns with beta-residualized returns for trend momentum components.** — Residualizing returns removes market-wide beta exposure, aligning the factor's alpha with the beta-neutral long-short book and reducing the impact of market-correlated noise.
2. **Introduced an Amihud-based liquidity filter to dynamically scale microstructure reversion signals.** — Weighting reversion signals by liquidity (Amihud) ensures the signal focuses on high-conviction, tradable reversals rather than noise in illiquid names, effectively reducing turnover.
3. **Increased signal smoothing by shifting from short-term operators to 60-day EMA and DECAYLINEAR(252).** — Longer smoothing horizons increase signal persistence and reduce raw rank autocorrelation, which directly lowers the turnover regularizer penalty.

