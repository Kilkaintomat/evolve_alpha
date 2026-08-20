# Factor `b97ea609` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c2f7eaca`; explore=`61ee87e7`; inspirations=`543b961d`, `427ad1e7`

## Why this mutation
I addressed the signal stagnation and high autocorrelation by replacing the static EMA(15) smoothing with a faster-decaying EMA(8) and incorporating a non-linear volatility-weighted volume component. This structure targets the high turnover regularizer penalty while diversifying away from the style-crowded momentum components as suggested by the high style_max_corr.

## Insights used
- [strategy_mutation][harmful][high]: Factor is too stable (autocorr 0.991) and suffers from high signal turnover (24.2). Replace the final EMA(15) smoothing with a faster decay to increase turnover and responsiveness to regime shifts.
- [strategy_mutation][beneficial][high]: Current Martin ratio (-3.887) indicates poor tail-risk management. Incorporate a max-return penalty (lottery effect) by subtracting a small rank of recent max daily returns to avoid buying volatile junk.
- [strategy_mutation][fragile][high]: Current signal is heavily dependent on momentum-style components (trend_signal). Introduce a non-linear interaction between volatility and volume (e.g., volume-volatility product) to create a genuinely new anomaly and reduce style correlation.

## Concrete changes from the parent
1. **Replaced static EMA smoothing with a faster-decaying EMA(8) and integrated a lottery-effect penalty based on recent maximum returns.** — This increases signal responsiveness and reduces autocorrelation while simultaneously filtering out volatile 'lottery' stocks that often underperform, directly addressing the negative Martin ratio.
2. **Introduced a non-linear volume-volatility interaction component to the composite signal.** — By interacting volume with volatility, we capture liquidity-based regimes rather than raw momentum, effectively diversifying the signal source and reducing style-max-corr.

