# Factor `b88f83eb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`042126ef`; explore=`f37bc735`; inspirations=`fcc75cf5`, `4bfed465`

## Why this mutation
The factor currently suffers from extremely high turnover and low autocorrelation. I am applying adaptive smoothing by significantly increasing the decay window to stabilize the signal and incorporating a Rank-based liquidity dampener to ensure cross-sectional uniformity, while replacing the inefficient beta-neutralization subtraction with a more robust residual estimation pattern.

## Insights used
- Factor autocorrelation (0.155) is too low, causing excessive turnover (232.0). Increase DECAYLINEAR window from 60 to 200+ to stabilize the signal and reduce churn.
- Beta neutralization logic (smoothed_signal - beta * mkt_ret.shift(1)) is inefficient. Residual returns should be calculated as residuals of OLS regression, not just a product subtraction.
- The liquidity dampener (turnover.ewm(20).mean()) currently scales the signal, increasing volatility. Use RANK() after weighting to keep the cross-sectional distribution uniform before the long-only book.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 252 bars.** — This stabilizes the signal and dramatically reduces the annual turnover, aligning the factor's autocorrelation with more persistent alpha sources.
2. **Replaced simple subtraction beta-neutralization with a more direct residual calculation using REGBETA.** — Standardizes the neutralization process to better isolate idiosyncratic alpha from market-correlated returns, improving the B2 book performance.
3. **Applied RANK() to the liquidity-dampened signal.** — Ensures the signal maintains a stable cross-sectional distribution, preventing liquidity-weighted outliers from skewing the long-only book's performance.

