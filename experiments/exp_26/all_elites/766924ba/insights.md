# Factor `766924ba` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b641fbef`; explore=`3fedaf29`; inspirations=`3c92e39f`, `9f95a130`

## Why this mutation
The current alpha suffers from aggressive signal turnover and poor regime stability. I introduced a liquidity-weighted momentum mechanism to provide structural alpha and replaced the binary regime flip with a continuous logistic function to improve signal persistence and reduce churn, addressing both the turnover and performance consistency metrics.

## Insights used
- turnover_optimization
- regime_adaptation
- new_mechanism

## Concrete changes from the parent
1. **Replaced binary regime-switching with a continuous logistic gating function applied to the market trend.** — Binary switches introduce discontinuities that destroy signal persistence and inflate turnover. A logistic gate (sigmoid) provides a smooth, differentiable transition that adapts to regime changes without abrupt signals.
2. **Incorporated a cross-sectional liquidity-weighted momentum component.** — Liquidity-weighted momentum filters out low-conviction trends, ensuring the factor focuses on institutional-grade price moves, which is vital for building independent, style-diversified alpha.
3. **Replaced volatile raw signals with rank-based normalization.** — Rank-based normalization is inherently robust to price outliers and heteroskedasticity, preventing extreme market volatility from skewing the cross-sectional ordering and reducing unnecessary signal churn.

