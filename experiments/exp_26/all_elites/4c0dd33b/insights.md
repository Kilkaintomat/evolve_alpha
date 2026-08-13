# Factor `4c0dd33b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d951f7bd`; explore=`8216f0c1`; inspirations=`41b2adb7`, `41babfed`

## Why this mutation
The signal turnover was identified as a primary performance bottleneck; by incorporating an overnight vs. intraday momentum decomposition gated by a liquidity-adjusted cross-sectional lead-lag term, we aim to capture idiosyncratic alpha while reducing churn. The move to a longer DECAYLINEAR window and regime-gating via USDRUB trends addresses Martin ratio consistency and signal persistence concerns.

## Insights used
- turnover_reduction
- mechanism_overspecification
- strategy_mutation

## Concrete changes from the parent
1. **Introduced an adaptive USDRUB trend gate to filter signals based on macro regime.** — This regime-filtering reduces spurious signals during high FX volatility, which likely contributes to the observed poor consistency (Martin_recency) in the parent.
2. **Increased signal smoothing window and applied a non-linear Amihud liquidity scale.** — Extending the smoothing window reduces turnover costs, while non-linear scaling of Amihud values avoids the information dilution caused by standard RANKing, improving signal differentiation.
3. **Added a cross-sectional lead-lag term using past market returns.** — This captures market-beta asymmetries, providing a structural edge independent of standard price-volume momentum, intended to boost rank_ic.

