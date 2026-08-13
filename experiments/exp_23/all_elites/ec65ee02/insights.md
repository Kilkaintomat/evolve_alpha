# Factor `ec65ee02` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8e2ae1c8`; explore=`cd606ac9`; inspirations=`80a912da`, `d5842fac`

## Why this mutation
This mutation preserves the high-performing momentum and mean-reversion components while introducing two critical improvements: a sensitivity-adjusted liquidity interaction and a macro-regime gate. By moving away from static EMA windows towards a dynamic volatility-conditioned structure, we aim to improve Martin recency and reduce signal churn without sacrificing rank-IC.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Introduced dynamic volatility-conditioned macro regime gate.** — Replacing static damping with a 252-day trend filter on IMOEX returns helps filter out systemic noise, improving consistency across different macro regimes and reducing drawdowns.
2. **Implemented non-linear interaction between liquidity-beta and Amihud spikes.** — By multiplying the momentum signal by a liquidity-beta risk modifier, we capture unique microstructure anomalies that are otherwise masked by pure momentum, diversifying the strategy's niche.
3. **Reduced EMA smoothing window from 20 to 10.** — Testing a shorter window improves signal responsiveness to recent idiosyncratic information, balancing the turnover penalty against the need for faster information incorporation.

