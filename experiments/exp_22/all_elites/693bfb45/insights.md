# Factor `693bfb45` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e782f9d8`; explore=`d7afff91`; inspirations=`cf1fd631`, `a0d9fd2c`

## Why this mutation
The current model uses a high-turnover reversal mechanism that conflicts with its trend-following components, leading to low IC stability and excessive trade costs. I am replacing the additive reversal with a nonlinear cross-sectional interaction and incorporating a macro-conditioned liquidity filter to align signals with persistent regimes.

## Insights used
- The signal currently uses an additive combination of 30d trend linearity and a 5d reversal. The low IC and poor Sharpe suggest these components conflict; introduce a nonlinearity using SIGNEDPOWER or EXP.
- Factor turnover (122.0) is too high given the fitness regularizer (0.305). Increase the lookback window for the reversal component from 5 bars to 10 or 21 to reduce churn.
- The model lacks long-term microstructure information. Incorporate intraday range (high-low)/close as a volatility proxy to refine the denominator in 'raw_signal' instead of relying solely on standard deviation of returns.

## Concrete changes from the parent
1. **Replaced additive reversal with a nonlinear interaction and smoothed the turnover.** — By multiplying the trend component by a nonlinear reversal term and extending the reversal window (from 5 to 21), we reduce signal churn while better capturing regime-dependent price mean reversion.
2. **Modernized volatility normalization using intraday range-based vol (Parkinson).** — Replacing standard deviation with Parkinson-style range scaling provides a more robust estimator for liquidity-constrained regimes, improving the risk-adjustment of the trend signal.

