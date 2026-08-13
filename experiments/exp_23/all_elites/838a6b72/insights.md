# Factor `838a6b72` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`691f2b36`; explore=`db30e52a`; inspirations=`e1fdc0ed`, `06c098c4`

## Why this mutation
To address the high turnover and performance inconsistency, I introduced a microstructure friction proxy (Corwin-Schultz) and replaced the rigid 90-day decay with a more responsive 40-day window. The combination of smoother Z-normalized components and a dynamic volatility-scaling mechanism aims to stabilize the ranking and reduce the turnover regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: Factor turnover is high (112.1) relative to autocorrelation (0.611), leading to a high regularizer penalty (0.280).
- [strategy_mutation][beneficial][high]: Negative martin_recency (-2.947) suggests significant drawdown inconsistency. Apply a volatility-normalization step (TS_STD) at the final stage.
- [mechanism_expansion][beneficial][high]: Explore 'microstructure friction' by adding a Corwin-Schultz spread proxy (high/low ratios over 2 days) to replace or complement the current Parkinson/turnover-based liquidity risk component.

## Concrete changes from the parent
1. **Integrated a 2-day Corwin-Schultz spread proxy as a liquidity-friction factor.** — Corwin-Schultz captures bid-ask spread information from high/low prices, providing a more robust measure of transaction friction than simple turnover ratios. This helps identify securities where liquidity risk is likely to impair execution.
2. **Transitioned to a more responsive 40-day DECAYLINEAR smoothing for the composite signal.** — The previous 90-day window was too slow, leading to high turnover and tracking errors. Shorter windows improve signal reactivity to recent market shifts while retaining persistence.
3. **Added a final TS_STD-based volatility normalization step before Z-scoring.** — Volatility-weighting at the final stage helps dampen the signal during periods of elevated idiosyncratic noise, addressing the inconsistent performance (poor Martin_recency) identified in the evaluation.

