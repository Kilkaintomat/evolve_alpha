# Factor `69548b5d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e788db0b`; explore=`0150167a`; inspirations=`cf3d1828`, `8b9d3c7a`

## Why this mutation
I integrated a beta-neutralization layer to address the lack of market context and replaced the high-turnover binary logic with a continuous liquidity-proxy mechanism. This approach preserves the core momentum signal while smoothing the path with DECAYLINEAR to improve stability and reduce the turnover penalty.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- Factor autocorrelation (0.959) is very high, leading to high turnover regularizer (0.061). Shorten the DECAYLINEAR window from 20 to 10 or 12 to capture faster signal decay without increasing costs.
- The factor ignores market-wide context (IMOEX). Include beta-neutralization by subtracting the regression of the signal against mkt_ret, which is currently missing and likely contributes to the negative Sharpe (-0.365).

## Concrete changes from the parent
1. **Implemented beta-neutralization by regressing the raw signal against market returns and subtracting the product.** — Neutralizing against the market return ensures the signal focuses on idiosyncratic price behavior, which is essential to reduce style correlation and improve risk-adjusted returns.
2. **Replaced absolute volume with turnover ratio (volume / shares outstanding) and shortened the smoothing window.** — Turnover is a more granular liquidity proxy than absolute volume; combined with a reduced decay window (12 bars), this adaptation balances faster information capture with reduced signal churn.

