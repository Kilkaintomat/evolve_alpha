# Factor `ab9b9cc9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9cbed0db`; explore=`64c94fd4`; inspirations=`88a25a35`, `b3a86318`

## Why this mutation
The new mechanism targets volume-price divergence (VWAP/Close) to capture liquidity-driven microstructure pressure while residualizing against market beta to isolate idiosyncratic alpha. By introducing DECAYLINEAR, we stabilize the signal to reduce churn and turnover-related penalties, directly addressing the high turnover issues observed in parent programs.

## Insights used
- strategy_mutation [beneficial] [high]: The factor ignores beta-residualization. Explicitly subtract beta * mkt_ret to focus on idiosyncratic stock alpha.
- new_mechanism [beneficial] [medium]: Incorporate volume-price interplay by using the ratio of 'value' to 'volume' (VWAP) against 'close' to capture liquidity-based pressure.
- strategy_mutation [harmful] [high]: High turnover destroys fitness via the 0.0025 penalty.

## Concrete changes from the parent
1. **Implemented a beta-residual volume-price divergence signal with linear decay.** — Residualizing against market beta isolates idiosyncratic alpha, while the VWAP/Close ratio captures microstructure imbalances. Applying a 60-bar DECAYLINEAR filter suppresses noise-driven churn, reducing signal turnover and associated commission costs.

