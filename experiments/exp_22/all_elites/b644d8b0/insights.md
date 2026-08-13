# Factor `b644d8b0` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`be08b9aa`; explore=`bb63e9c3`; inspirations=`17461277`, `fcb96177`

## Why this mutation
The previous mechanism suffered from extreme turnover and lag by using 500-day windows. I am replacing the static 500-day windows with a multi-scale decay approach and introducing a 'gap' factor (overnight return) to capture idiosyncratic information, while simplifying the liquidity friction signals to reduce crowding.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced long fixed-window (500d) lookbacks with multi-scale decay windows (20d-60d) to increase responsiveness to regime shifts.** — Long lookbacks (500d) were causing significant lag and PnL decay in recent generations; shorter, decay-weighted windows capture microstructure and liquidity shocks more effectively for T+1 execution.
2. **Introduced an 'overnight gap' signal (Open/Close) and simplified liquidity friction to a single Amihud-volatility interaction.** — The previous model relied on diffuse signals; adding the overnight gap provides a direct, idiosyncratic signal uncorrelated with the daily range, while simplifying liquidity measures reduces library crowding.

