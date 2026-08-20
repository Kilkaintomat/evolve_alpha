# Factor `e01d99ff` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`82579af3`; inspirations=`f409f5c4`, `5d94029f`

## Why this mutation
I am combining the structural logic of momentum-gap analysis with liquidity-based cross-sectional normalization to address the high turnover and beta-sensitivity issues identified in Parent 1 and Parent 2. By incorporating a beta-neutralized price return and normalizing the signal with volume-weighted turnover, the factor targets residual alpha while reducing the churn penalty.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_change][neutral][high]
- [performance_bottleneck][harmful][high]

## Concrete changes from the parent
1. **Beta-neutralize input returns using a 250-bar rolling regression against market returns.** — The negative B2 net_pnl in the parents indicated market-beta dependency; residualizing the returns ensures the signal focuses on stock-specific alpha.
2. **Normalize price-based gap signals with daily turnover and use a 60-bar rolling window for more stable regime adaptation.** — High turnover and excessive rank autocorrelation (0.996) required moving toward smoother, liquidity-conditioned metrics to lower the turnover regularizer.

