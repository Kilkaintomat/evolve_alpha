# Factor `0e003fd8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`833eb758`; explore=`98ea55f3`; inspirations=`0e39c4f6`, `76236a91`

## Why this mutation
Used a combination of overnight-intraday decomposition (beneficial) and liquidity-risk management (beneficial) to stabilize the signal. By replacing the noisy conviction term with a persistent volume-weighted trend and replacing absolute volatility scaling with relative rank, we mitigate the churn observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][high]
- [threshold_tuning][fragile][low]

## Concrete changes from the parent
1. **Replaced absolute volatility scaling with a relative rank-based normalization; specifically applied TS_RANK(TS_STD(mkt, 20), 252).** — Absolute volatility gates lead to extreme scaling during market shocks; relative rank provides a consistent cross-sectional signal intensity regardless of local macro volatility levels.
2. **Shifted from absolute volume-weighted return to a relative liquidity-weighted conviction factor; specifically used 1/turnover to penalize crowded names.** — High turnover often signals liquidity crowding; inverse turnover weighting reduces exposure to these names, which previously caused the high turnover and erratic performance observed in the parent.
3. **Refined overnight-intraday decomposition by splitting signals into distinct terms.** — Separating overnight gap drift from active session trend allows the model to respond differently to news-driven overnight events versus liquidity-driven intraday trends, improving signal granularity.

