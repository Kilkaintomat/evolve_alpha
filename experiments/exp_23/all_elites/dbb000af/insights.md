# Factor `dbb000af` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`692152ee`; explore=`bb51fb4c`; inspirations=`fd5a3d45`, `b441db50`

## Why this mutation
The current mechanism is a high-turnover VWAP-close deviation strategy. By integrating Amihud liquidity filtering and cross-sectional RANK transformation, we convert a noisy price-microstructure anomaly into a stable, liquidity-conditioned signal, addressing the turnover penalty and low B2 performance.

## Insights used
- [strategy_mutation][harmful][high]: The current turnover is extremely high (264.5 annual), leading to a 0.661 penalty. The factor is too fast (autocorr 0.041).
- [mechanism_expansion][beneficial][medium]: The VWAP-close spread is a pure microstructure proxy. Combine this with the Amihud liquidity measure (abs_ret / value) to filter out signals where liquidity is insufficient to support the trade.
- [signal_optimization][harmful][high]: Invert the signal or apply a ranking transform to the VWAP spread component to test if the alpha is essentially a mean-reversion signal.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity filter to suppress signals in regimes of insufficient liquidity.** — High turnover and poor B2 performance often stem from trading illiquid names that move based on noise rather than trend. By dividing the signal by a 20-day mean of the Amihud ratio, we prevent the factor from signaling on micro-cap noise.
2. **Applied DECAYLINEAR smoothing to the final signal and performed a cross-sectional RANK transformation.** — These changes address the extreme volatility of the raw VWAP spread. Smoothing reduces churn (lowering the penalty), while RANK ensures the signal input is distributionally robust for the long-only engine.

