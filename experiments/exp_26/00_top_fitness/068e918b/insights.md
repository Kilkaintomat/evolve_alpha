# Factor `068e918b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9325500d`; explore=`b5d32696`; inspirations=`97245536`, `cd0d1c57`

## Why this mutation
I am combining the robust momentum-liquidity framework with a new overnight gap microstructure component to capture untapped alpha. By slowing the EMA smoothing back to 25 days, I address the turnover penalty and autocorrelation issues observed in recent parents while keeping the core trend signal active.

## Insights used
- turnover_optimization: High turnover (70.6) and high autocorrelation (0.933) indicate inefficiency. EMA(10) is too fast; increase EMA smoothing window to 20-40 days to reduce churn and penalty.
- strategy_innovation: Add an overnight vs. intraday component. The current signal uses only volume/ret. Incorporating (close - open) / open captures overnight gap signals, adding a distinct mechanism.
- strategy_mutation: Replace static 60d DECAYLINEAR with a time-varying window based on recent volatility.

## Concrete changes from the parent
1. **Integrated an overnight gap signal into the raw signal synthesis.** — Adding (open/close_prev - 1.0) captures microstructure information distinct from daily returns, helping to decorrelate the alpha factor from standard momentum, which usually improves B2_sharpe.
2. **Increased EMA smoothing window from 10 to 25 days.** — Lowering the sensitivity of the final rank signal reduces signal churn and the turnover regularizer penalty, addressing the observed autocorrelation spike in the lineage.
3. **Implemented volatility-scaled trend decay.** — Replacing static windows with dynamic regimes helps maintain signal persistence during high volatility, improving recency-weighted consistency (martin_recency).

