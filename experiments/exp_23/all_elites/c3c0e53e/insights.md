# Factor `c3c0e53e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fdd691d9`; explore=`d30d3a36`; inspirations=`342dcb53`, `3ca67649`

## Why this mutation
The current reversal strategy is overly crowded and suffers from high turnover due to inefficient microstructure modeling. By incorporating a beta-residualization step (to isolate stock-specific skill) and switching to a volume-weighted range-based liquidity interaction, I am forcing the mechanism away from generic reversal to a more robust, idiosyncratic signal structure.

## Insights used
- [strategy_mutation][harmful][high]: The current mechanism is a style clone (style_max_corr 0.912) of standard reversal. Replace the simple reversal and Amihud ratio with a volume-weighted price-gap analysis to improve uniqueness and alpha.
- [strategy_mutation][harmful][high]: The B2_sharpe (-0.688) confirms the beta-neutral performance is poor. Introduce an explicit market-residualization step using REGBETA(ret, mkt_ret, 252) to remove systematic risk before calculating alpha.
- [strategy_mutation][beneficial][medium]: Improve the microstructure edge by replacing simple RANK(Amihud) with an interaction between intra-day price range (High-Low/Close) and turnover to better capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Integrated an explicit market-residualization step using REGBETA to isolate idiosyncratic alpha.** — The B2_sharpe metrics indicated that our previous signals were contaminated by market noise; residualizing against the market (mkt_ret) corrects this, aligning our alpha with the specific long-only book objective.
2. **Replaced simple reversal with a non-linear interaction between volatility, liquidity, and price-volume gaps.** — Simple reversal is crowded and inefficient; interacting the High-Low range with turnover (a measure of liquidity stress) captures idiosyncratic microstructure friction that pure reversal signals ignore, reducing style correlation with canonical benchmarks.

